#!/bin/bash
# Rode no Cloud Shell, nao na VM.
# Uso: bash deploy/criar-vm.sh ID_DO_PROJETO
# A zona us-central1-a entra no free tier da e2-micro. Sao Paulo nao entra.
set -euo pipefail

PROJETO="${1:-}"
ZONA="us-central1-a"
if [ -z "$PROJETO" ]; then
  echo "Uso: bash deploy/criar-vm.sh ID_DO_PROJETO"
  exit 1
fi

gcloud config set project "$PROJETO"
gcloud services enable compute.googleapis.com

if ! gcloud compute firewall-rules describe filaaed-8080 >/dev/null 2>&1; then
  gcloud compute firewall-rules create filaaed-8080 \
    --direction=INGRESS \
    --action=ALLOW \
    --rules=tcp:8080 \
    --target-tags=filaaed-web \
    --description="Abre a FilaAED na porta 8080"
fi

FAMILIA="debian-12"
if ! gcloud compute images describe-from-family "$FAMILIA" --project=debian-cloud >/dev/null 2>&1; then
  FAMILIA="debian-13"
fi

if ! gcloud compute instances describe filaaed --zone="$ZONA" >/dev/null 2>&1; then
  gcloud compute instances create filaaed \
    --zone="$ZONA" \
    --machine-type=e2-micro \
    --image-family="$FAMILIA" \
    --image-project=debian-cloud \
    --boot-disk-size=20GB \
    --boot-disk-type=pd-standard \
    --tags=filaaed-web
fi

echo "IP publico (muda se a VM for desligada):"
gcloud compute instances describe filaaed \
  --zone="$ZONA" \
  --format="get(networkInterfaces[0].accessConfigs[0].natIP)"
echo "Processamento da e2-micro: free tier, desde que seja a unica e a zona seja us-central1, us-east1 ou us-west1."
echo "O IP publico custa cerca de US$ 0,005 por hora. Depois da apresentacao: bash deploy/desligar.sh"
