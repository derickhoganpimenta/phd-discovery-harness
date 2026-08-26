# Custom API domain

Each target can expose its generated API on a custom host instead of the default `api.localhost:8080/{slug}`.

## Platform UI

1. Open target → **Edit**
2. Set **API host mode** to `custom`
3. Enter **Custom API host** (e.g. `api.acme.localhost`)
4. Save and copy DNS instructions from the target detail page

## Production DNS

```text
Type: CNAME
Name: api.acme.com
Value: gateway.phddiscoveryharness.com
TTL: 300

Type: TXT
Name: _phd-verify.api.acme.com
Value: phd-verify=<token shown in UI>
```

Click **Verify DNS** after records propagate. The gateway serves the API only after `dns_verified_at` is set for custom hosts.

## Local development

Add to `/etc/hosts`:

```text
127.0.0.1 api.acme.localhost
```

Or use Caddy on port 8080 — custom hosts must route to the gateway container (extend `Caddyfile` as needed).

Access:

```text
http://api.acme.localhost:8080/{slug}/v1/members
http://api.acme.localhost:8080/{slug}/docs
```

## Troubleshooting

| Issue | Action |
|-------|--------|
| DNS verify fails | Confirm TXT record matches token exactly |
| 404 on custom host | Ensure Caddy/gateway receives correct `Host` header |
| SSL errors in prod | Enable on-demand TLS in Caddy after CNAME is valid |
