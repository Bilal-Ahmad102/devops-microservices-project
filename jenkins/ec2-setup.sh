#!/bin/bash
# Installs Java 21, Jenkins, Docker and Git on Ubuntu 24.04. Run with sudo, or paste as EC2 user data.
set -euxo pipefail
apt-get update
apt-get install -y fontconfig openjdk-21-jre git docker.io wget
install -d -m 755 /etc/apt/keyrings
wget -O /etc/apt/keyrings/jenkins-keyring.asc https://pkg.jenkins.io/debian-stable/jenkins.io-2026.key
echo "deb [signed-by=/etc/apt/keyrings/jenkins-keyring.asc] https://pkg.jenkins.io/debian-stable binary/" \
  > /etc/apt/sources.list.d/jenkins.list
apt-get update
apt-get install -y jenkins
usermod -aG docker jenkins
systemctl enable docker jenkins
systemctl restart jenkins
