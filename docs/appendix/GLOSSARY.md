# Glossary

| Term | Meaning in AdaptiveVision |
|---|---|
| Anomaly | A visual pattern that differs from the learned normal reference; not necessarily a known defect class |
| Patch | A local feature-grid vector representing a region/neighbourhood of an image |
| Feature extractor | Frozen WideResNet50-2 network producing intermediate visual representations |
| Memory bank | Collection of normal feature vectors used as nearest-neighbour references |
| M0 | Immutable initial normal memory constructed from Fit data |
| M_dyn | Dynamically appended vectors admitted during adaptation |
| Coreset | Smaller representative subset selected from a larger feature collection |
| AN-1 | One-nearest-neighbour anomaly distance |
| Squared-L2 | Squared Euclidean distance; no square root |
| tau0 | Calibrated image-level alarm threshold |
| tau_patch | Calibrated patch novelty threshold |
| epsilon_corr | Maximum patch distance considered a corroborating match |
| Quarantine | Temporary store of gated candidate patches awaiting independent support |
| TTL | Time-to-live, measured here in subsequent reviewed alarm steps |
| D-to-N error | Defective image incorrectly labelled normal by reviewer |
| N-to-D error | Normal image incorrectly labelled defective by reviewer |
| FIFO | First-in, first-out queue ordering |
| Review step | One alarmed image selected from the queue and processed by the simulated reviewer; advances quarantine TTL |
| Mask-overlap proxy | Geometric overlap of an embedding-grid location with a resized defect mask; not an exact feature receptive field |
| Closed-loop | Each arm's memory changes subsequent alarms and therefore its future queue |
| Common-queue replay | Diagnostic comparison using a shared review sequence rather than arm-specific queues |
| Eval leakage | Any use of held-out evaluation information to choose or modify the method |
| MPS | Apple's Metal Performance Shaders backend for PyTorch |
| AUROC | Area under the receiver operating characteristic curve |
| AP | Average precision |
| Pixel AP | Average precision over pixel-level anomaly scores and masks |
