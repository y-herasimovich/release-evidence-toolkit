"""v0.1 resource limits shared by execution and document generation."""

MAX_DOCUMENT_BYTES = 32 * 1024 * 1024
# JSON can use six ASCII bytes per retained input byte (e.g. NUL -> \\u0000).
# 2 MiB raw retention reserves at most 12 MiB for captured JSON string content.
MAX_RUN_CAPTURE_BYTES = 2 * 1024 * 1024
