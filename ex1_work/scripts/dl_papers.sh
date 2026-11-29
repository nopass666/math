#!/bin/bash
set -u
dl () {
  slug="$1"; url="$2"
  mkdir -p "downloads/$slug"
  if [ -s "downloads/$slug/paper.pdf" ]; then echo "SKIP $slug exists"; return; fi
  code=$(curl -sSL --ssl-no-revoke --compressed --max-time 180 -A "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36" -w "%{http_code}" "$url" -o "downloads/$slug/paper.pdf")
  sz=$(wc -c < "downloads/$slug/paper.pdf" 2>/dev/null || echo 0)
  magic=$(head -c 5 "downloads/$slug/paper.pdf" 2>/dev/null || true)
  echo "$slug | http=$code | bytes=$sz | magic=$magic"
}
dl favaro2014 "https://journals.plos.org/plosone/article/file?id=10.1371/journal.pone.0103460&type=printable"
dl favaro2015 "https://www.nature.com/articles/srep17255.pdf"
dl favaro2023 "https://pmc.ncbi.nlm.nih.gov/articles/PMC10565386/pdf/rspb.2023.1029.pdf"
dl osiecka2023 "https://www.nature.com/articles/s41598-023-35857-3.pdf"
dl thiebault2019b "https://onlinelibrary.wiley.com/doi/pdfdirect/10.1111/jav.02032?download=true"
dl thiebault2019a "https://peerj.com/articles/8240.pdf"
dl pichegru2013 "https://www.int-res.com/articles/esr2013/19/n019p255.pdf"
