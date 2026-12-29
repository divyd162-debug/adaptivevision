import { expect, test } from "@playwright/test";
import { execFileSync, spawn, type ChildProcess } from "node:child_process";
import { createHash } from "node:crypto";
import { existsSync, mkdtempSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const CURRENT_DIR = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(CURRENT_DIR, "../../..");
const APP_PY =
  process.env.AV_E2E_PYTHON ??
  path.join(REPO_ROOT, ".runtime/visual-review-venv/bin/python");
const SERVER_SCRIPT = path.join(CURRENT_DIR, "server.py");

interface ServerInfo {
  url: string;
  workspace_root: string;
  model_configured: boolean;
}

async function waitForServer(readyFile: string): Promise<ServerInfo> {
  const deadline = Date.now() + 20_000;
  while (Date.now() < deadline) {
    if (existsSync(readyFile)) {
      const info = JSON.parse(readFileSync(readyFile, "utf-8")) as ServerInfo;
      try {
        const res = await fetch(`${info.url}/api/v1/healthz`);
        if (res.ok) return info;
      } catch {
        // Server still booting.
      }
    }
    await new Promise((r) => setTimeout(r, 150));
  }
  throw new Error("CI model-free FastAPI E2E server failed to start in time");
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

test("model-free CI smoke: real FastAPI, SQLite, built SPA, manual review, supersession, and export", async ({
  page,
}, testInfo) => {
  const metaDir = mkdtempSync(path.join(tmpdir(), "av_v8_ci_meta_"));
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
      AV_E2E_NO_MODEL: "1",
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
    expect(info.model_configured).toBe(false);

    // 1. Diagnostics report not_configured worker with zero path leakage and security headers.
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
    expect(diag.worker.status).toBe("not_configured");
    expect(diag.worker.offline_only).toBe(true);
    expect(diagText).not.toContain(info.workspace_root);

    // 2. Cross-origin mutating request rejected (CSRF Origin guard).
    const csrfRes = await fetch(`${info.url}/api/v1/collections`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Origin: "https://attacker.example",
      },
      body: JSON.stringify({ name: "Blocked" }),
    });
    expect(csrfRes.status).toBe(403);

    // 3. Empty Collections -> create collection -> empty overview + missing index notice.
    await page.goto(info.url);
    await expect(page.getByText("No collections yet")).toBeVisible();
    await page.getByLabel("Collection name (required)").fill("CI Smoke Set");
    await page.getByLabel("Description (optional)").fill("Model-free CI fixture");
    await page.getByRole("button", { name: "Create collection" }).click();
    await expect(page.getByText('Created collection "CI Smoke Set"')).toBeVisible();
    await page.getByRole("link", { name: "CI Smoke Set" }).click();
    await expect(page.getByText("Collection is empty")).toBeVisible();
    await expect(page.getByText(/Index is missing/)).toBeVisible();
    const colId = page.url().split("/collections/")[1]!.split("/")[0]!;

    // 4. Upload 4 valid PNGs (incl. exact-byte dup) + rejected GIF + corrupt PNG.
    await page.getByRole("link", { name: "Upload images" }).click();
    await page.locator("#image-upload-input").setInputFiles([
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
    await expect(
      page.getByText(/UNSUPPORTED_MEDIA_TYPE: unrecognized or unsupported image file/),
    ).toBeVisible();

    // 5. Search surfaces missing-index state honestly (no mock retrieval).
    await page.getByRole("link", { name: "Search" }).click();
    await expect(page.getByText(/Index is missing/)).toBeVisible();
    await expect(page.getByText(/indexing\.cli/)).toBeVisible();
    await page.getByRole("button", { name: "Run hybrid retrieval" }).click();
    await expect(page.getByRole("alert")).toContainText("INDEX_MISSING");

    // 6. Manual side-by-side comparison, zoom, ontology validation, modal Escape, Event 1 + Event 2 supersession.
    await page.goto(`${info.url}/collections/${colId}/compare`);
    await expect(page.getByText("Side-by-side viewport")).toBeVisible();
    await page.getByRole("button", { name: "200%" }).click();
    await expect(page.getByText("Zoom 200%").first()).toBeVisible();
    await page.getByRole("button", { name: "Fit (100%)" }).click();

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
      .fill("CI smoke manual review assertion.");
    await page.getByRole("button", { name: "Review & confirm assessment" }).click();
    await expect(page.getByRole("dialog")).toBeVisible();
    await page.keyboard.press("Escape");
    await expect(page.getByRole("dialog")).toBeHidden();

    await page.getByRole("button", { name: "Review & confirm assessment" }).click();
    await page.getByRole("button", { name: /Confirm & submit immutable event/i }).click();
    await expect(page.getByText(/Immutable review event recorded:/)).toBeVisible();

    await page
      .getByRole("button", { name: /Record correction \(supersedes current\)/i })
      .click();
    await page
      .getByRole("group", { name: /1\. Assessment quality/i })
      .getByRole("radio", { name: /insufficient_image_quality/i })
      .check();
    await page
      .getByRole("textbox", { name: /^Rationale/i })
      .fill("CI smoke superseding assertion.");
    await page.getByRole("button", { name: /Review & confirm correction/i }).click();
    await page.getByRole("button", { name: /Confirm & submit immutable event/i }).click();
    await expect(page.getByText("SUPERSEDED")).toBeVisible();

    // 7. History reload & authoritative CURRENT / SUPERSEDED badges.
    await page.getByRole("link", { name: "History", exact: true }).click();
    await expect(page.getByRole("tab", { name: /All immutable events \(2\)/ })).toBeVisible();
    await page.reload();
    await page.getByRole("tab", { name: /All immutable events \(2\)/ }).click();
    await expect(page.getByText("CURRENT", { exact: true })).toBeVisible();
    await expect(page.getByText("SUPERSEDED", { exact: true })).toBeVisible();
    await page.getByRole("link", { name: "Pair history" }).first().click();
    await expect(page.getByText(/Supersession timeline \(2 event\(s\)\)/)).toBeVisible();

    // 8. Sanitized JSONL audit export + SHA-256 verification.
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
    const event1 = JSON.parse(lines[1]!) as Record<string, any>;
    expect(event1.retrieval_source).toBe("manual");
    expect(jsonlText).not.toContain(info.workspace_root);
    expect(jsonlText).not.toContain("idempotency_key");

    // 9. Error recovery state (nonexistent collection UUID + Refresh button).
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
