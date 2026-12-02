#!/bin/sh
set -eu
umask 077
: "${PGHOST:?}" "${PGDATABASE:?}" "${PGUSER:?}" "${PGPASSWORD:?}"
: "${BACKUP_BUCKET:?}" "${BACKUP_BUCKET_OWNER:?}" "${AWS_REGION:?}"
export AWS_PAGER="" PGCONNECT_TIMEOUT=15
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
trap 'exit 1' HUP INT TERM
archive="$work/database.dump"
pg_dump --no-password --format=custom --no-owner --no-acl --file="$archive"
pg_restore --list "$archive" > /dev/null
bytes=$(wc -c < "$archive" | tr -d ' ')
if [ "$bytes" -gt 5000000000 ]; then
    echo "Backup exceeds the single-upload limit. Provision multipart backups." >&2
    exit 1
fi
openssl dgst -sha256 -binary -out "$work/digest" "$archive"
checksum=$(openssl base64 -A -in "$work/digest")
key="proofdeck/daily/$(date -u +%Y%m%dT%H%M%SZ)-$(cat /proc/sys/kernel/random/uuid).dump"
returned=$(aws s3api put-object --bucket "$BACKUP_BUCKET" --expected-bucket-owner "$BACKUP_BUCKET_OWNER" \
    --key "$key" --body "$archive" --server-side-encryption AES256 \
    --checksum-algorithm SHA256 --checksum-sha256 "$checksum" --query ChecksumSHA256 --output text)
if [ "$returned" != "$checksum" ]; then
    echo "Object store did not confirm the archive checksum." >&2
    exit 1
fi
printf 'Verified upload of %s bytes to s3://%s/%s (SHA-256 base64 %s)\n' "$bytes" "$BACKUP_BUCKET" "$key" "$checksum"
