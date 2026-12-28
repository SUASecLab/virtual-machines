#!/bin/bash
set -e

# Credentials must match the Stage 2 handoff (/root/stage3_handoff.txt on Stage 2)
Exam_User="exam_reader"
Exam_pswd="CampusGrades2026!"
Flag_Content="FLAG{lateral_movement_credential_reuse_success}"

# SSH is the lateral-movement entry point from Stage 2
apt-get update && apt-get install -y openssh-server
systemctl enable ssh
systemctl start ssh

useradd -m "$Exam_User"
echo "$Exam_User:$Exam_pswd" | chpasswd

echo "$Flag_Content" > /home/$Exam_User/final_Marks.txt
echo "$Flag_Content" >> /tmp/flags.txt
chown $Exam_User:$Exam_User /home/$Exam_User/final_Marks.txt

echo "Stage 3 setup complete."


# --- Lab networking: interface-agnostic DHCP (makes the one-file build reproducible) ---
# The Debian installer hard-codes the NIC name seen at install time. Under the lab's
# libvirt domain the NIC can appear under a different name (e.g. ens4), so the ifupdown
# stanza never brings it up and the VM boots with no network. Hand every ethernet
# interface to systemd-networkd via a wildcard match so any en* device gets DHCP on boot.
# systemd-networkd performs DHCP itself, so no separate dhcp-client package is needed.
cat > /etc/network/interfaces <<'NETEOF'
auto lo
iface lo inet loopback
NETEOF

mkdir -p /etc/systemd/network
cat > /etc/systemd/network/10-lab-dhcp.network <<'NETEOF'
[Match]
Name=en*

[Network]
DHCP=yes
NETEOF

systemctl enable systemd-networkd
# --- end lab networking ---
