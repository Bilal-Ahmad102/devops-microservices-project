#!/bin/bash
# bench.sh NAME USERS SPAWN_RATE DURATION : run Locust and record replicas and CPU every 15 s
K="sudo -u jenkins -H kubectl"; mkdir -p ~/results && chmod 777 ~/results
( while true; do echo "== $(date +%T)"; $K get hpa --no-headers 2>/dev/null; $K get deploy --no-headers; $K top pods --no-headers 2>/dev/null; sleep 15; done ) > ~/results/$1.watch &
W=$!
sudo docker run --rm --network host -u "$(id -u)" -v ~/shop/load:/load -v ~/results:/out locustio/locust \
  -f /load/locustfile.py --headless -u $2 -r $3 -t $4 -H http://192.168.49.2:30080 --csv /out/$1 --html /out/$1.html --only-summary
kill $W
