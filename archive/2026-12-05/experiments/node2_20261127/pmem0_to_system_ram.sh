#!/bin/bash
# Owner 28-11: "ook optane als echt systeem ram is nog beter" + "verplaats die data kimi mag weggegooid".
# Turns pmem0 (Optane, ~1 TB) from an fsdax ext4 filesystem into system RAM (kmem, its own NUMA node), after moving
# /mnt/pmem0/casmi26 to pmem1 and deleting kimi-k2.7-tail. Run with sudo, ONLY when nothing uses /mnt/pmem0 any more.
# Every step checks first; on anything unexpected the script stops before the destructive part.
set -euo pipefail
LOG=/home/knight2/casmi26/logs/pmem0_to_system_ram.log; exec > >(tee -a "$LOG") 2>&1
echo "=== $(date -u) pmem0 -> system RAM ==="
[ "$(id -u)" = 0 ] || { echo "run with sudo"; exit 1; }
# 0. nothing may still use pmem0
if lsof +D /mnt/pmem0 2>/dev/null | grep -v "^COMMAND" | grep -q .; then echo "STOP: processes still use /mnt/pmem0:"; lsof +D /mnt/pmem0 | awk '{print $1,$2}' | sort -u; exit 2; fi
# 1. move our data to pmem1 and verify it
mkdir -p /mnt/pmem1/casmi26
rsync -a --delete /mnt/pmem0/casmi26/ /mnt/pmem1/casmi26/
S0=$(du -sb /mnt/pmem0/casmi26 | cut -f1); S1=$(du -sb /mnt/pmem1/casmi26 | cut -f1); echo "casmi26 bytes pmem0=$S0 pmem1=$S1"
[ "$S0" = "$S1" ] || { echo "STOP: size mismatch after copy"; exit 3; }
chown -R knight2:knight2 /mnt/pmem1/casmi26
# 2. delete kimi (owner approved) and make sure nothing else is on pmem0
rm -rf /mnt/pmem0/kimi-k2.7-tail
LEFT=$(ls -A /mnt/pmem0 | grep -v -E "^(casmi26|lost\+found)$" || true); [ -z "$LEFT" ] || { echo "STOP: unexpected content on pmem0: $LEFT"; exit 4; }
# 3. unmount and disable the pmem0 fstab lines (keep a backup)
umount /mnt/pmem0
cp /etc/fstab /etc/fstab.bak_pmem0_$(date -u +%Y%m%dT%H%M%SZ)
sed -i 's|^/dev/pmem0 |#disabled-claude-28-11 /dev/pmem0 |' /etc/fstab; grep -n pmem /etc/fstab
# 4. path compatibility: /mnt/pmem0/casmi26 -> /mnt/pmem1/casmi26
ln -sfn /mnt/pmem1/casmi26 /mnt/pmem0/casmi26; ls -la /mnt/pmem0/
# 5. namespace0.0 -> devdax, then system RAM (daxctl), persistent via the daxctl config
command -v daxctl >/dev/null || DEBIAN_FRONTEND=noninteractive apt-get install -y daxctl
ndctl create-namespace -f -e namespace0.0 --mode=devdax
DEV=$(daxctl list | python3 -c "import json,sys; d=json.load(sys.stdin); d=d if isinstance(d,list) else [d]; print([x['chardev'] for x in d][0])"); echo "dax device: $DEV"
daxctl reconfigure-device --mode=system-ram "$DEV"
mkdir -p /etc/daxctl.conf.d
printf '[reconfigure-device %s]\nnvdimm.uuid = %s\nmode = system-ram\nonline = true\nmovable = true\n' "$DEV" "$(ndctl list -n namespace0.0 | python3 -c 'import json,sys; d=json.load(sys.stdin); d=d[0] if isinstance(d,list) else d; print(d["uuid"])')" > /etc/daxctl.conf.d/casmi26-pmem0.conf
cat /etc/daxctl.conf.d/casmi26-pmem0.conf
# 6. memory tiering: cold pages may be demoted from DRAM to the Optane node
echo 1 > /sys/kernel/mm/numa/demotion_enabled || true
numactl -H | head -8; free -g
echo "=== done $(date -u) ==="
