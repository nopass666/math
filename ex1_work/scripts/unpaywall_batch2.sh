#!/bin/bash
OUT="unpaywall"
mkdir -p "$OUT"
while IFS='|' read -r key doi; do
  [ -z "$doi" ] && continue
  f="$OUT/${key}.json"
  if [ ! -s "$f" ]; then
    curl -sL --ssl-no-revoke --max-time 45 "https://api.unpaywall.org/v2/${doi}?email=research@example.com" -o "$f"
    echo "fetched $key ($doi) $(wc -c < "$f") bytes"
    sleep 0.4
  else
    echo "cached $key"
  fi
done <<'LIST'
favaro2014|10.1371/journal.pone.0103460
favaro2015|10.1038/srep17255
favaro2023|10.1098/rspb.2023.1029
osiecka2023|10.1038/s41598-023-35857-3
thiebault2019b|10.1111/jav.02032
thiebault2019a|10.7717/peerj.8240
aubin2000|10.1098/rspb.2000.1112
aubin2002|10.1242/jeb.205.24.3793
pichegru2013|10.3354/esr00477
kondo2009|10.1111/j.1468-5884.2009.00399.x
marler2004|10.1196/annals.1298.034
mcinnes2020|10.1111/ibi.12806
sugiura2007|10.1002/ajp.20447
thiebault2016|10.1111/1365-2656.12455
LIST
