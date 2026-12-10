#!/usr/bin/env bash
# One-time setup of a fresh Ubuntu 24.04 EC2 instance.
# Run on the server:  bash deploy/aws/setup-ec2.sh
set -euo pipefail

echo "==> Installing Docker Engine + Compose plugin (official Docker repository)"
sudo apt-get update -y
sudo apt-get install -y ca-certificates curl git
sudo install -m 0755 -d /etc/apt/keyrings
sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
sudo chmod a+r /etc/apt/keyrings/docker.asc
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] \
https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo "$VERSION_CODENAME") stable" \
  | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null
sudo apt-get update -y
sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin

# Let the 'ubuntu' user run docker without sudo (takes effect after re-login).
sudo usermod -aG docker "$USER"

echo "==> Adding 2 GB swap (extra memory on disk) so small instances don't run out during builds"
if [ ! -f /swapfile ]; then
  sudo fallocate -l 2G /swapfile
  sudo chmod 600 /swapfile
  sudo mkswap /swapfile
  sudo swapon /swapfile
  echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab
fi

echo "==> Done. Log out and back in (so the docker group applies), then:"
echo "    cd deploy/aws && cp .env.example .env && nano .env && docker compose up -d --build"
