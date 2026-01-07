# Kubernetes Version Manager with Slack Notifications

A complete Kubernetes solution that performs version audits and binary integrity verification, automatically sending formatted reports to Slack.

![Status](https://img.shields.io/badge/status-ready-green)
![License](https://img.shields.io/badge/license-MIT-blue)

---

## 📑 Table of Contents

- [Quick Start](#-quick-start)
- [Features](#-features)
- [Architecture](#-architecture)
- [Deployment Options](#-deployment-options)
- [Slack Setup](#-slack-app-setup)
- [What You'll Get](#-what-youll-get-in-slack)
- [Configuration](#-configuration)
- [Security](#-security)
- [Troubleshooting](#-troubleshooting)
- [Cleanup](#-cleanup)

---

## 🚀 Quick Start

### Prerequisites

- Docker installed
- Minikube running (for Kubernetes)
- Slack app configured with bot token
- Docker Hub account (for public deployment)
- **OpenAI API key** (optional - for AI-powered analysis)

### Configuration Setup

The application uses a `config.yaml` file for configuration.

1. **Copy the example config:**
```bash
cp config.yaml.example config.yaml
```

2. **Edit `config.yaml` with your values:**
```yaml
slack:
  bot_token: "xoxb-your-actual-token"
  channel: "#kube-versions"

docker:
  username: "your-dockerhub-username"

openai:
  api_key: "sk-your-openai-key"  # Optional
  enabled: true
```

3. **Note:** `config.yaml` is in `.gitignore` and will NOT be committed

### Fastest Deployment

**1. Setup Configuration:**
```bash
# Create config file from example
make config

# Edit config.yaml with your secrets
# - slack.bot_token
# - docker.username  
# - openai.api_key (optional)
```

**2. Deploy:**
```bash
# Build and push to Docker Hub
make docker-login
make docker-build  # Uses docker.username from config.yaml

# Setup Kubernetes
make setup-minikube

# Deploy (uses secrets from config.yaml)
make helm-deploy
```

**3. Check Results:**
```bash
make logs
```

---

## ✨ Features

### 🔍 Version & Integrity Verification

#### 1. Integrity Verification
- **SHA256 hash verification** of `kubelet` and `kube-apiserver` binaries
- **No node access required** - extracts binaries from pods via Kubernetes API
- Compares calculated hashes against **official Kubernetes release data**
- Detects tampering, corruption, or unauthorized modifications
- Supports all Kubernetes versions via official release endpoints

#### 2. Version & Feature Audit
- **Current version detection** via Kubernetes API
- **Latest stable version** fetched from `https://dl.k8s.io/release/stable.txt`
- **Version gap analysis** (e.g., "2 minor versions behind")
- **Missing features identification** comparing current vs. latest versions
- **Feature categorization** (security, API, performance, new features)

### 📱 Slack Integration
- **Rich formatted messages** with real-time status
- **Interactive HTML reports** with complete version and integrity details
- **Critical issue highlighting** for integrity mismatches
- **Version gap visualization** with upgrade recommendations
- **Missing features breakdown** with impact assessment
- **Color-coded status indicators** (Healthy/Outdated/Critical)

### 🤖 AI-Powered Analysis (Optional)
- **OpenAI integration** for intelligent version insights
- **Missing features analysis** with descriptions and impact levels
- **Risk prioritization** of version gaps
- **Actionable upgrade roadmaps**
- **Business impact assessment**
- **Security and compatibility analysis**

### ☸️ Kubernetes Native
- Runs as Kubernetes Job or CronJob
- Sidecar container design for flexibility
- Secure secret management
- RBAC for safe execution
- Resource limits and health checks
- No host/node access required

---

## 🏗️ Architecture

```
┌──────────────────────────────────────────────┐
│      kube-version-check                       │
│                                              │
│  ┌──────────────┐     ┌───────────────────┐  │
│  │version-scanner│     │  slack-notifier   │  │
│  │  Container   │◄────┤  Container        │  │
│  │  Scans Vers  │     │  Reads Results    │  │
│  │  & Integrity │     │  Sends to Slack   │  │
│  └──────┬───────┘     └────────┬──────────┘  │
│         │                      │             │
│         ▼                      ▼             │
│      Shared Volume        Slack Channel      │
└──────────────────────────────────────────────┘
```

---

## 📋 Deployment Options

### 🐍 Local Testing

Test the Slack integration locally before deploying to Kubernetes:

```bash
# Install dependencies
make install

# Test (uses config.yaml)
make test
```

This will:
- Test Slack connection
- Send a test message
- Generate a sample version report
- Upload an HTML report

### ☸️ Kubernetes Deployment

#### Option 1: Helm (Recommended)

**One-time Job:**
```bash
make helm-deploy
```

**CronJob (Daily at 9 AM):**
```bash
make helm-deploy-cron
```

#### Option 2: kubectl/kustomize

**One-time Job:**
```bash
make deploy
```

**CronJob:**
```bash
make deploy-cron
```

---

## 🔧 Slack App Setup

1. **Create a Slack App:**
   - Go to https://api.slack.com/apps
   - Click "Create New App" → "From scratch"
   - Name it (e.g., "Kubernetes Version Manager")
   - Select your workspace

2. **Add Bot Token Scopes:**
   - Go to "OAuth & Permissions"
   - Add Bot Token Scopes:
     - `chat:write`
     - `files:write`
     - `files:read`

3. **Install to Workspace:**
   - Click "Install to Workspace"
   - Copy the "Bot User OAuth Token" (starts with `xoxb-`)

4. **Add to Channel:**
   - Invite the bot to your channel: `/invite @YourBotName`

5. **Add Token to Config:**
   - Add the token to `config.yaml`:
   ```yaml
   slack:
     bot_token: "xoxb-your-token-here"
     channel: "#kube-versions"
   ```

---

## 📊 What You'll Get in Slack

### 1. Rich Formatted Message
- Current vs. latest version comparison
- Binary integrity status
- Version gap information
- Critical issues (if any)
- Recommendations

### 2. Interactive HTML Report
- **Downloadable HTML file** with full details
- **Version comparison** with visual indicators
- **Binary integrity verification** results with SHA256 hashes
- **Missing features** list (if OpenAI enabled)
- **Recommendations** with priority levels
- **AI insights** (if OpenAI enabled) with:
  - Executive summary
  - Risk assessment
  - Prioritized action plan
  - Business impact analysis

---

## ⚙️ Configuration

### config.yaml Structure

```yaml
# Slack Configuration
slack:
  bot_token: "xoxb-your-oauth-token"
  channel: "#kube-versions"
  default_channel: "#general"

# Kubernetes Configuration
kubernetes:
  output_dir: "/tmp/version-scan-results"
  max_wait_time: 300  # seconds
  namespace: "kube-versions"

# Docker Hub Configuration
docker:
  username: "your-dockerhub-username"
  image_name: "kube-version-manager"
  image_tag: "latest"

# OpenAI Configuration (Optional)
openai:
  api_key: "sk-your-openai-api-key"
  enabled: true
  model: "gpt-4"

# Application Configuration
app:
  debug: false
  test_mode: false
  log_level: "INFO"
```

### Environment Variables

All config values can also be set via environment variables:
- `SLACK_BOT_TOKEN`
- `SLACK_CHANNEL`
- `OPENAI_API_KEY`
- `VERSION_SCAN_OUTPUT_DIR`
- etc.

---

## 🔒 Security

### RBAC Permissions

The application requires minimal Kubernetes permissions:
- **Read-only access** to nodes, pods, services
- **Exec access** to pods (for binary extraction)
- **List access** to deployments, replicasets, daemonsets

### Secret Management

- Secrets stored in Kubernetes `Secret` resources
- Never committed to git
- Can be managed via `make secret` command

### Binary Integrity

- Binaries are extracted from pods (no direct node access)
- SHA256 verification against official Kubernetes releases
- Detects tampering or unauthorized modifications

---

## 🐛 Troubleshooting

### Common Issues

**1. "No pods found containing binary"**
- Ensure the cluster has control plane pods running
- Check that pods are in `kube-system` or `default` namespace
- Verify RBAC permissions are correctly applied

**2. "Failed to fetch latest stable version"**
- Check internet connectivity from the cluster
- Verify `https://dl.k8s.io/release/stable.txt` is accessible
- Check network policies if using a restricted cluster

**3. "SHA256 hash mismatch"**
- This may indicate:
  - Binary has been modified or tampered with
  - Using a custom Kubernetes build
  - Version mismatch between binary and cluster version
- Investigate the source of the binaries

**4. "OpenAI API errors"**
- Verify API key is correct
- Check API quota/rate limits
- Ensure model name is correct (default: `gpt-4`)

### Debug Mode

Enable debug logging:
```yaml
app:
  debug: true
  log_level: "DEBUG"
```

### View Logs

```bash
# View all logs
make logs

# View specific container
kubectl logs job/kube-version-check -n kube-versions -c version-scanner
kubectl logs job/kube-version-check -n kube-versions -c slack-notifier
```

---

## 🧹 Cleanup

### Remove Deployment

**Helm:**
```bash
make helm-clean
```

**kubectl:**
```bash
make clean
```

### Remove Everything

```bash
# Remove Helm release
helm uninstall kube-version-manager --namespace kube-versions

# Remove namespace
kubectl delete namespace kube-versions

# Remove RBAC
kubectl delete clusterrole kube-versions-role
kubectl delete clusterrolebinding kube-versions-binding
```

---

## 📚 Project Structure

```
k8s-version-manager-slack/
├── src/
│   ├── version_scanner/      # Version and integrity scanning
│   │   ├── __init__.py
│   │   └── scanner.py
│   ├── version_analyzer/     # Analysis with OpenAI
│   │   ├── __init__.py
│   │   └── analyzer.py
│   ├── slack_app/            # Slack integration
│   │   ├── client.py
│   │   ├── formatter.py
│   │   └── notifier.py
│   ├── utils/                # Utilities
│   │   ├── config.py
│   │   ├── logger.py
│   │   └── html_report.py
│   ├── app.py                # Main application
│   ├── main.py               # Entry point
│   ├── Dockerfile
│   └── requirements.txt
├── k8s/                      # Kubernetes manifests
│   ├── namespace.yaml
│   ├── rbac.yaml
│   ├── kube-version-job.yaml
│   ├── kube-version-cronjob.yaml
│   └── slack-secret.yaml
├── helm/                     # Helm charts
│   └── kube-version-manager/
├── config.yaml.example       # Configuration template
├── Makefile                  # Build and deployment commands
└── README.md
```

---

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

---

## 📄 License

MIT License - see LICENSE file for details

---

## 🙏 Acknowledgments

- Built following the same patterns as `k8s-certs-manager-slack` and `k8s-kube-bench-slack`
- Uses official Kubernetes release data from `dl.k8s.io`
- OpenAI integration for enhanced analysis

