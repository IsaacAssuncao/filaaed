#!/bin/bash
# Rode no Cloud Shell. Para a VM e solta o IP efemero, que e o que gera custo.
set -euo pipefail
gcloud compute instances stop filaaed --zone=us-central1-a
echo "VM desligada. O processamento ja era gratuito. O IP publico deixa de ser cobrado."
