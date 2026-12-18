#!/bin/zsh
cd "${0:A:h}" || exit 1
export PATH="/usr/local/bin:/opt/homebrew/bin:$PATH"
export WATSONX_URL=https://ca-tor.ml.cloud.ibm.com
export WATSONX_MODEL_ID=${WATSONX_MODEL_ID:-meta-llama/llama-3-3-70b-instruct}
echo "SmartDesk AI • Toronto • $WATSONX_MODEL_ID"
read -r "WATSONX_PROJECT_ID?Paste your sandbox Project ID and press Return: " || exit 1
[[ -n "$WATSONX_PROJECT_ID" ]] || exit 1
read -rs "WATSONX_API_KEY?Paste your IBM Cloud API key (hidden) and press Return: " || exit 1
echo
[[ -n "$WATSONX_API_KEY" ]] || exit 1
export WATSONX_PROJECT_ID WATSONX_API_KEY
echo "Open the address below. Check Use IBM watsonx.ai and submit the VPN example. Control-C stops the server."
exec python3 app.py --port 8020
