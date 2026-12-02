FROM alpine:3.24
RUN apk add --no-cache postgresql16-client aws-cli openssl && adduser -D -u 10001 backup
COPY backup.sh /usr/local/bin/proofdeck-backup
USER backup
ENTRYPOINT ["/bin/sh", "/usr/local/bin/proofdeck-backup"]
