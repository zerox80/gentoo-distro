#!/bin/sh
# A stand-in for the installer's helper (test/helper_backend_test.dart): it
# answers every request with its id, a little slowly, the way the real one
# answers a scan, so that requests overlap.
while IFS= read -r line; do
  id=$(printf '%s' "$line" | sed -n 's/.*"id":\([0-9]*\).*/\1/p')
  method=$(printf '%s' "$line" | sed -n 's/.*"method":"\([^"]*\)".*/\1/p')
  sleep 0.05
  case "$method" in
    hello)
      printf '{"id":%s,"result":{"distro_name":"Oboro OS","firmware":"uefi","taken_names":["root"]}}\n' "$id" ;;
    generate-passphrase)
      row=$(printf '%021d' 0 | tr 0 1)
      rows=$(for _ in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20 21; do printf '"%s",' "$row"; done)
      printf '{"id":%s,"result":{"passphrase":"one two three four five","words":5,"qr":[%s]}}\n' "$id" "${rows%,}" ;;
    check-settings)
      printf '{"id":%s,"result":{"problems":[]}}\n' "$id" ;;
    install)
      printf '{"id":%s,"result":{"started":true}}\n' "$id"
      printf '{"event":"progress","step":"copy","fraction":0.5,"steps":["copy"]}\n'
      printf '{"event":"finished","ok":true}\n' ;;
    boom)
      printf '{"id":%s,"error":{"code":"internal","message":"it broke"}}\n' "$id" ;;
    quit)
      printf '{"id":%s,"result":{"ok":true}}\n' "$id"
      exit 0 ;;
    *)
      printf '{"id":%s,"result":{}}\n' "$id" ;;
  esac
done
