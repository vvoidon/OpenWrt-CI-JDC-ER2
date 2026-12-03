#!/usr/bin/env bash
# Shared helpers; callers enable errexit/nounset/pipefail.

retry() {
	local attempt
	for attempt in 1 2 3; do
		if "$@"; then
			return 0
		fi
		echo "Attempt $attempt/3 failed: $1" >&2
		if ((attempt < 3)); then
			sleep "${RETRY_DELAY:-5}"
		fi
	done
	return 1
}
