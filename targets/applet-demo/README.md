# Legacy Applet Demo Target

Simulates a Java applet shell page that communicates with a JSON HTTP backend (typical enterprise pattern).

Playwright **cannot** click inside native Java applets. The harness discovers APIs from **network traffic** captured while the page loads.

```bash
npm run dev
# http://localhost:3002
```

Register in harness:

- URL: `http://host.docker.internal:3002`
- UI surface: **Legacy embedded**
- Discovery mode: **agent** or **heuristic**

Ground truth: `targets/applet-demo/ground-truth.json`
