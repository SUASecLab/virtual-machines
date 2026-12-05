#!/bin/bash

# Install Apache
apt-get install -y apache2

# Install Maria DB
apt-get install -y mariadb-server

# ospos installation
apt-get install -y wget unzip
cd /tmp
wget https://github.com/opensourcepos/opensourcepos/releases/download/3.4.1/opensourcepos.3.4.1.5f395d.zip

rm -f /var/www/html/index.html
unzip /tmp/opensourcepos.3.4.1.5f395d.zip -d /var/www/html

# creating database ospos
mysql -u root -e "CREATE DATABASE ospos CHARACTER
SET utf8mb4 COLLATE utf8mb4_unicode_ci";

mysql -u root -e "CREATE USER 'ospos'@'%' IDENTIFIED BY 'pointofsale'; GRANT ALL PRIVILEGES ON ospos.* TO 'ospos'@'%'; FLUSH PRIVILEGES;"