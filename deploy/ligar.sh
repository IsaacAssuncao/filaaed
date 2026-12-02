#!/bin/bash
# Rode no Cloud Shell na manha da apresentacao. O IP muda a cada desligamento.
set -euo pipefail
gcloud compute instances start filaaed --zone=us-central1-a
echo "IP publico de hoje:"
gcloud compute instances describe filaaed \
  --zone=us-central1-a \
  --format="get(networkInterfaces[0].accessConfigs[0].natIP)"
