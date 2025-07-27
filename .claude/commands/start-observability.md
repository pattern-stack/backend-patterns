Run this command in the background using nohup:

```
nohup sh /Users/doug/Dug/projects/claude-code-hooks-multi-agent-observability/scripts/start-system.sh > /dev/null 2>&1 &
```

This will start the observability system in the background and allow you to continue using the terminal.

To control the observability platform:
- Start: `/Users/doug/Dug/projects/claude-code-hooks-multi-agent-observability/scripts/start-system.sh`
- Reset/Stop: `/Users/doug/Dug/projects/claude-code-hooks-multi-agent-observability/scripts/reset-system.sh`
- Test: `/Users/doug/Dug/projects/claude-code-hooks-multi-agent-observability/scripts/test-system.sh`