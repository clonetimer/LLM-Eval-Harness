# One-shot Gold-first source import

The original source package is imported as one atomic, hash-verified batch.

Upload the exact file `original_gold_first_kernel_vendor.zip` to this directory using this repository branch:

`feat/vendor-gold-first-kernel`

Target path:

`migration/original_gold_first_kernel_vendor.zip`

Expected SHA-256:

`e5a2b6bf643a95dc28784f056a0f20fc3743b982a3f7233fbb9bbd279c9d7a39`

Pushing that single archive triggers `.github/workflows/import-gold-first-source.yml`. The workflow verifies the archive and every source file hash, copies the original package/test/verifier byte-for-byte, generates the required board fixture, runs the original 41-test suite and independent verifier plus row/aggregate tamper controls, removes the transport archive, and commits all imported files in one batch. It then dispatches the full repository CI.

Do not rename or recompress the archive. Do not manually copy or edit the Python files.
