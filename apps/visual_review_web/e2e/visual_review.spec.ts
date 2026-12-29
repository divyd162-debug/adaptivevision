import { expect, test } from "@playwright/test";
import { execFileSync, spawn, type ChildProcess } from "node:child_process";
import { createHash } from "node:crypto";
import { existsSync, mkdtempSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const CURRENT_DIR = path.dirname(fileURLToPath(import.meta.url));

interface ServerInfo {
  url: string;
  config_path: string;
  workspace_root: string;
  model_dir: string;
  worker_python: string;
}

const REPO_ROOT = path.resolve(CURRENT_DIR, "../../..");
const APP_PY = path.join(REPO_ROOT, ".runtime/visual-review-venv/bin/python");
const SERVER_SCRIPT = path.join(CURRENT_DIR, "server.py");

async function waitForServer(readyFile: string): Promise<ServerInfo> {
  const deadline = Date.now() + 20_000;
  while (Date.now() < deadline) {
    if (existsSync(readyFile)) {
      const info = JSON.parse(readFileSync(readyFile, "utf-8")) as ServerInfo;
      try {
        const res = await fetch(`${info.url}/api/v1/healthz`);
        if (res.ok) return info;
      } catch {
        // Still booting.
      }
    }
    await new Promise((r) => setTimeout(r, 150));
  }
  throw new Error("E2E ephemeral FastAPI server failed to start in time");
}

function generateFixtures(targetDir: string): Record<string, string> {
  const script = `
import json, sys
from pathlib import Path
from PIL import Image, ImageDraw
out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
specs = [
  ("sample_a.png", (15, 94, 138), (217, 119, 6)),
  ("sample_b.png", (153, 27, 27), (22, 101, 52)),
  ("sample_c.png", (67, 56, 202), (180, 83, 9)),
]
for fname, c1, c2 in specs:
  img = Image.new("RGB", (64, 64), (235, 238, 242))
  d = ImageDraw.Draw(img)
  d.rectangle([8, 8, 56, 56], fill=c1)
  d.ellipse([20, 20, 44, 44], fill=c2)
  img.save(out / fname, format="PNG")
(out / "sample_a_dup.png").write_bytes((out / "sample_a.png").read_bytes())
g1 = Image.new("RGB", (16, 16), (255, 0, 0))
g1.save(out / "anim.gif", format="GIF")
(out / "corrupt.png").write_bytes(b"not a valid png file")
print(json.dumps({k: str(out / k) for k in ["sample_a.png","sample_a_dup.png","sample_b.png","sample_c.png","anim.gif","corrupt.png"]}))
`;
  const raw = execFileSync(APP_PY, ["-c", script, targetDir], {
    encoding: "utf-8",
    env: { ...process.env, PYTHONDONTWRITEBYTECODE: "1" },
  });
  return JSON.parse(raw) as Record<string, string>;
}

test("full local workflow with real FastAPI, SQLite, offline DINOv2 worker, and built SPA", async ({
  page,
}, testInfo) => {
  const metaDir = mkdtempSync(path.join(tmpdir(), "av_v7_meta_"));
  const readyFile = path.join(metaDir, "ready.json");
  const fixturesDir = path.join(metaDir, "fixtures");
  const fixtures = generateFixtures(fixturesDir);

  const serverProc: ChildProcess = spawn(APP_PY, [SERVER_SCRIPT], {
    cwd: REPO_ROOT,
    env: {
      ...process.env,
      PYTHONPATH: "src",
      PYTHONDONTWRITEBYTECODE: "1",
      AV_E2E_READY_FILE: readyFile,
    },
    stdio: ["ignore", "pipe", "pipe"],
  });

  const pageErrors: string[] = [];
  const cspViolations: string[] = [];
  page.on("pageerror", (err) => pageErrors.push(err.message));
  page.on("console", (msg) => {
    if (msg.type() === "error" && /Content Security Policy/i.test(msg.text())) {
      cspViolations.push(msg.text());
    }
  });

  let info: ServerInfo | null = null;
  try {
    info = await waitForServer(readyFile);

    // 1. Verify loopback security headers + diagnostics sanitization + Host/Origin enforcement.
    const diagRes = await fetch(`${info.url}/api/v1/diagnostics`);
    expect(diagRes.status).toBe(200);
    expect(diagRes.headers.get("x-content-type-options")).toBe("nosniff");
    expect(diagRes.headers.get("x-frame-options")).toBe("DENY");
    expect(diagRes.headers.get("referrer-policy")).toBe("no-referrer");
    expect(diagRes.headers.get("content-security-policy")).toContain("default-src 'self'");
    expect(diagRes.headers.get("cache-control")).toBe("no-store");
    const diagText = await diagRes.text();
    const diag = JSON.parse(diagText) as Record<string, any>;
    expect(diag.status).toBe("ready");
    expect(diag.worker.status).toBe("ready");
    expect(diag.worker.offline_only).toBe(true);
    expect(diagText).not.toContain(info.workspace_root);
    expect(diagText).not.toContain(info.model_dir);

    // Confirm cross-origin mutating browser Origin header is rejected.
    const csrfRes = await fetch(`${info.url}/api/v1/collections`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Origin: "https://evil.example",
      },
      body: JSON.stringify({ name: "CSRF Blocked" }),
    });
    expect(csrfRes.status).toBe(403);

    // 2. Empty Collections listing.
    await page.goto(info.url);
    await expect(page.getByText("No collections yet")).toBeVisible();

    // 3. Create collection via UI.
    await page.getByLabel("Collection name (required)").fill("E2E Synthetic Set");
    await page.getByLabel("Description (optional)").fill("Real loopback E2E fixture");
    await page.getByRole("button", { name: "Create collection" }).click();
    await expect(page.getByText('Created collection "E2E Synthetic Set"')).toBeVisible();
    await page.getByRole("link", { name: "E2E Synthetic Set" }).click();

    // 4. Empty Collection overview + missing index notice.
    await expect(page.getByText("Collection is empty")).toBeVisible();
    await expect(page.getByText(/Index is missing/)).toBeVisible();
    const colUrl = page.url();
    const colId = colUrl.split("/collections/")[1]!.split("/")[0]!;

    // 5. Upload 4 valid PNGs (incl. exact-byte dup) + 1 rejected GIF + 1 corrupt PNG.
    await page.getByRole("link", { name: "Upload images" }).click();
    const uploadInput = page.locator("#image-upload-input");
    await uploadInput.setInputFiles([
      fixtures["sample_a.png"]!,
      fixtures["sample_a_dup.png"]!,
      fixtures["sample_b.png"]!,
      fixtures["sample_c.png"]!,
      fixtures["anim.gif"]!,
      fixtures["corrupt.png"]!,
    ]);
    await expect(page.getByText("Accepted: 4")).toBeVisible();
    await expect(page.getByText("Rejected: 2")).toBeVisible();
    await expect(page.getByText(/Exact-byte duplicate candidates: 1/)).toBeVisible();
    await expect(page.getByText(/UNSUPPORTED_MEDIA_TYPE: unrecognized or unsupported image file/)).toBeVisible();

    // 6. Search while index is missing -> CLI instructions & INDEX_MISSING error.
    await page.getByRole("link", { name: "Search" }).click();
    await expect(page.getByText(/Index is missing/)).toBeVisible();
    await expect(page.getByText(/indexing\.cli/)).toBeVisible();
    await page.getByRole("button", { name: "Run hybrid retrieval" }).click();
    await expect(page.getByRole("alert")).toContainText("INDEX_MISSING");

    // 7. Build real immutable index using existing offline DINOv2-small worker CLI.
    execFileSync(
      APP_PY,
      [
        "-m",
        "adaptivevision.visual_review.indexing.cli",
        "--config",
        info.config_path,
        "--collection-id",
        colId,
        "--worker-python",
        info.worker_python,
        "--model-dir",
        info.model_dir,
      ],
      {
        cwd: REPO_ROOT,
        env: { ...process.env, PYTHONPATH: "src", PYTHONDONTWRITEBYTECODE: "1" },
      },
    );

    // 8. Reload Search -> Index ready -> run hybrid search -> inspect separated channels.
    await page.reload();
    await expect(page.getByText("Index ready")).toBeVisible();
    await page.getByRole("button", { name: "Run hybrid retrieval" }).click();
    await expect(page.getByText(/Candidate results \(/)).toBeVisible();
    await expect(page.getByText(/NOT identity confidence/i)).toBeVisible();
    await expect(page.getByText(/DINOv2 cosine:/).first()).toBeVisible();

    // 9. Open side-by-side comparison + zoom toggles.
    await page.getByRole("button", { name: "Compare & review" }).first().click();
    await expect(page.getByText("Side-by-side viewport")).toBeVisible();
    await page.getByRole("button", { name: "200%" }).click();
    await expect(page.getByText("Zoom 200%").first()).toBeVisible();
    await page.getByRole("button", { name: "Fit (100%)" }).click();

    // 10. Ontology validation: invalid same-unit + different-model / missing rationale.
    await page
      .getByRole("group", { name: /2\. Physical-unit relationship/i })
      .getByRole("radio", { name: /^same —/i })
      .check();
    await page
      .getByRole("group", { name: /3\. Product-model relationship/i })
      .getByRole("radio", { name: /^different —/i })
      .check();
    await page.getByRole("button", { name: "Review & confirm assessment" }).click();
    await expect(page.getByRole("alert")).toContainText(
      "Same physical unit cannot be combined with a different product model.",
    );

    // 11. Valid review, Escape modal dismissal, then submit Event 1.
    await page
      .getByRole("group", { name: /2\. Physical-unit relationship/i })
      .getByRole("radio", { name: /^different —/i })
      .check();
    await page
      .getByRole("group", { name: /3\. Product-model relationship/i })
      .getByRole("radio", { name: /^same —/i })
      .check();
    await expect(page.getByText("Same product model, different physical units")).toBeVisible();
    await page
      .getByRole("textbox", { name: /^Rationale/i })
      .fill("E2E initial assertion for testing only.");
    await page.getByRole("button", { name: "Review & confirm assessment" }).click();
    await expect(page.getByRole("dialog")).toBeVisible();
    await page.keyboard.press("Escape");
    await expect(page.getByRole("dialog")).toBeHidden();

    await page.getByRole("button", { name: "Review & confirm assessment" }).click();
    await page.getByRole("button", { name: /Confirm & submit immutable event/i }).click();
    await expect(page.getByText(/Immutable review event recorded:/)).toBeVisible();

    // 12. Record superseding correction (Event 2).
    await page
      .getByRole("button", { name: /Record correction \(supersedes current\)/i })
      .click();
    await page
      .getByRole("group", { name: /1\. Assessment quality/i })
      .getByRole("radio", { name: /insufficient_image_quality/i })
      .check();
    await page
      .getByRole("textbox", { name: /^Rationale/i })
      .fill("E2E superseding assertion.");
    await page.getByRole("button", { name: /Review & confirm correction/i }).click();
    await page.getByRole("button", { name: /Confirm & submit immutable event/i }).click();
    await expect(page.getByText("SUPERSEDED")).toBeVisible();

    // 13. History screen & deep-link reload + authoritative status badges.
    await page.getByRole("link", { name: "History", exact: true }).click();
    await expect(page.getByRole("tab", { name: /All immutable events \(2\)/ })).toBeVisible();
    await page.reload();
    await page.getByRole("tab", { name: /All immutable events \(2\)/ }).click();
    await expect(page.getByText("CURRENT", { exact: true })).toBeVisible();
    await expect(page.getByText("SUPERSEDED", { exact: true })).toBeVisible();
    await page.getByRole("link", { name: "Pair history" }).first().click();
    await expect(page.getByText(/Supersession timeline \(2 event\(s\)\)/)).toBeVisible();

    // 14. Sanitized Audit Export + real download SHA-256 verification.
    await page.getByRole("link", { name: "Export", exact: true }).click();
    await page.getByRole("button", { name: "Generate sanitized JSONL export" }).click();
    await expect(page.getByText(/Export generated:/)).toBeVisible();
    const downloadPromise = page.waitForEvent("download");
    await page.getByRole("link", { name: /Download review-audit-/i }).click();
    const download = await downloadPromise;
    const dlPath = path.join(testInfo.outputDir, download.suggestedFilename());
    await download.saveAs(dlPath);
    const jsonlText = readFileSync(dlPath, "utf-8");
    const lines = jsonlText.trim().split("\n");
    expect(lines.length).toBe(3);
    const manifest = JSON.parse(lines[0]!) as Record<string, any>;
    const eventsBlob = lines.slice(1).join("\n") + "\n";
    const actualSha = createHash("sha256").update(eventsBlob, "utf-8").digest("hex");
    expect(actualSha).toBe(manifest.content_sha256);
    expect(manifest.record_count).toBe(2);
    expect(jsonlText).not.toContain(info.workspace_root);
    expect(jsonlText).not.toContain("idempotency_key");

    // 15. Backend error state (nonexistent collection UUID) + retry button visible.
    await page.goto(`${info.url}/collections/00000000-0000-4000-8000-000000000000`);
    await expect(page.getByRole("alert")).toContainText("COLLECTION_NOT_FOUND");
    await expect(page.getByRole("button", { name: "Refresh" })).toBeVisible();

    expect(pageErrors).toEqual([]);
    expect(cspViolations).toEqual([]);
  } finally {
    serverProc.kill("SIGTERM");
    await new Promise<void>((resolve) => {
      const timer = setTimeout(() => {
        serverProc.kill("SIGKILL");
        resolve();
      }, 5000);
      serverProc.once("exit", () => {
        clearTimeout(timer);
        resolve();
      });
    });
    if (info) {
      expect(existsSync(info.workspace_root)).toBe(false);
    }
    rmSync(metaDir, { recursive: true, force: true });
  }
});
