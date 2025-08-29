# GitHub Actions Self-Hosted Runners Setup for Unraid

## File Locations on Unraid

Place these files in: `/mnt/user/appdata/github-runners/`

1. **docker-compose.yml** - Main configuration
2. **.env** - Token storage (create from .env.runners.example)

## Setup Instructions

### 1. SSH into your Unraid server
```bash
ssh root@your-unraid-ip
```

### 2. Create the directory structure
```bash
mkdir -p /mnt/user/appdata/github-runners
cd /mnt/user/appdata/github-runners
```

### 3. Copy the docker-compose.yml file
Copy the `docker-compose.runners.yml` content to:
```bash
nano /mnt/user/appdata/github-runners/docker-compose.yml
```

### 4. Generate Registration Tokens
Go to: https://github.com/pattern-stack/backend-patterns/settings/actions/runners

Click "New self-hosted runner" **4 times** to generate 4 unique tokens.

### 5. Create .env file with your tokens
```bash
nano /mnt/user/appdata/github-runners/.env
```

Add:
```env
RUNNER_TOKEN_1=FIRST_TOKEN_HERE
RUNNER_TOKEN_2=SECOND_TOKEN_HERE
RUNNER_TOKEN_3=THIRD_TOKEN_HERE
RUNNER_TOKEN_4=FOURTH_TOKEN_HERE
```

### 6. Start the runners
```bash
cd /mnt/user/appdata/github-runners
docker-compose up -d
```

### 7. Verify runners are online
Check logs:
```bash
docker-compose logs -f
```

You should see "Connected to GitHub" for each runner.

## Managing Runners

### View status
```bash
docker-compose ps
```

### Stop all runners
```bash
docker-compose down
```

### Restart a specific runner
```bash
docker-compose restart runner-2
```

### View logs for specific runner
```bash
docker-compose logs runner-1
```

### Scale up/down
Edit docker-compose.yml to add/remove runners, then:
```bash
docker-compose up -d
```

## Using in GitHub Actions

Your workflow already uses `runs-on: self-hosted` which will automatically distribute jobs across all 4 runners.

For specific runner targeting, use labels:
```yaml
runs-on: [self-hosted, runner-1]  # Use specific runner
```

## Monitoring

In GitHub repo settings → Actions → Runners, you'll see:
- unraid-runner-1 (Idle/Active)
- unraid-runner-2 (Idle/Active)
- unraid-runner-3 (Idle/Active)
- unraid-runner-4 (Idle/Active)

## Troubleshooting

### Runner not appearing
- Token expired (regenerate within 1 hour)
- Check logs: `docker-compose logs runner-1`

### Permission errors
```bash
chmod -R 777 /mnt/user/appdata/github-runners
```

### Clean restart
```bash
docker-compose down
rm -rf /mnt/user/appdata/github-runners/runner*/
docker-compose up -d
```
