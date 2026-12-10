#!/usr/bin/env bash
# Asks for the settings one by one and writes deploy/aws/.env, so nobody has to edit
# files on the server by hand. Then checks the domain points here and starts the app.
# Run on the server:  bash ~/societydesk/deploy/aws/configure.sh
set -euo pipefail
cd "$(dirname "$0")"

ask() {            # ask "Question" default  -> prints the answer (or the default)
  local answer
  read -r -p "$1 [${2}]: " answer
  echo "${answer:-$2}"
}
ask_secret() {     # like ask, but the typed/pasted text is NOT shown on screen
  local answer
  while true; do
    read -r -s -p "$1: " answer; echo >&2
    answer=$(echo "$answer" | tr -d '[:space:]')   # drop stray spaces/newlines from copy-paste
    # Hidden input looks like "nothing happened", so confirm what we got (start + length only).
    if [ -n "$answer" ]; then
      echo "   ✓ received ${#answer} characters, starts with: ${answer:0:8}..." >&2
      echo "$answer"; return
    fi
    echo "   ✗ nothing received. Paste with right-click → Paste (or Ctrl+Shift+V), then press Enter." >&2
  done
}

echo "== SocietyDesk settings (press Enter to keep the value in [brackets]) =="
DOMAIN=$(ask "Your subdomain" "frontdesk.atomtechsolution.com")
SUPABASE_URL=$(ask "Supabase Project URL" "https://qdkfgnlkildjgnsrwzcj.supabase.co")
PUBLISHABLE=$(ask_secret "Supabase PUBLISHABLE key (sb_publishable_...)  [paste, it stays hidden]")
SECRET=$(ask_secret "Supabase SECRET key (sb_secret_...)  [paste, it stays hidden]")
GROQ=$(ask_secret "Groq API key (gsk_...)  [paste, it stays hidden]")

# umask 077 -> the .env file is readable only by this user (it holds secrets)
umask 077
cat > .env <<EOF
DOMAIN=$DOMAIN

SUPABASE_URL=$SUPABASE_URL
SUPABASE_SERVICE_ROLE_KEY=$SECRET
GROQ_API_KEY=$GROQ
GROQ_MODEL=openai/gpt-oss-120b
RESEND_API_KEY=
EMAIL_FROM=SocietyDesk <onboarding@resend.dev>
FRONTEND_URL=https://$DOMAIN

NEXT_PUBLIC_SUPABASE_URL=$SUPABASE_URL
NEXT_PUBLIC_SUPABASE_ANON_KEY=$PUBLISHABLE
EOF
echo "Saved deploy/aws/.env"

# HTTPS only works if the domain already points at THIS server, so check before building.
MY_IP=$(curl -s https://checkip.amazonaws.com || true)
DNS_IP=$(getent ahostsv4 "$DOMAIN" | awk 'NR==1{print $1}' || true)
echo "This server's IP: ${MY_IP:-unknown}   |   $DOMAIN points to: ${DNS_IP:-nothing yet}"
if [ -n "$MY_IP" ] && [ "$MY_IP" != "$DNS_IP" ]; then
  echo "!! The domain does not point to this server yet."
  echo "   In Hostinger add/fix the A record (name: ${DOMAIN%%.*}, points to: $MY_IP),"
  echo "   wait 5-10 minutes, then run this script again."
  exit 1
fi

echo "== Building and starting the app (first time takes 5-15 minutes) =="
docker compose up -d --build
docker compose ps
echo
echo "Done! In 1-2 minutes open: https://$DOMAIN"
echo "If the page doesn't load, see the certificate log:  docker compose logs caddy | tail -20"
