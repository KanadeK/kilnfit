# Security policy

## Supported versions

The latest GitHub Release is supported. Security fixes are released from the
`main` branch; older alpha releases may be asked to upgrade.

## Report a vulnerability

Use the repository's **Security → Report a vulnerability** flow so details stay
private. Include the affected version, a minimal reproduction, impact, and any
suggested mitigation. Do not include credentials, private studio queues, or
unsafe kiln-operation instructions.

If private reporting is unavailable, open a public issue containing only a
request for private contact—do not publish exploit details.

## Security boundary

KilnFit reads local JSON/CSV and writes a local operations packet. It performs no
network requests, executes no input content, stores no credentials, and never
controls kiln hardware. Generated plans are advisory and always require a
qualified operator's physical review.
