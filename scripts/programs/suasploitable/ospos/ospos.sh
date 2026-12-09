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


# setting db user and pass in .env
sed -i -e "/^database\.\(default\|development\)\.username/s/'admin'/'ospos'/" /var/www/html/.env

# setting hashkey in .env
KEY=$(openssl rand -hex 32)
sed -i "s/^encryption.key = ''/encryption.key = 'hex2bin:$KEY'/" /var/www/html/.env

# installing php modules
apt-get install -y php libapache2-mod-php php-mysql php-gd php-bcmath php-intl php-mbstring php-curl php-xml
chown -R www-data:www-data /var/www/html/writable
chown -R www-data:www-data /var/www/html/public/uploads

rm -f /etc/apache2/sites-enabled/000-default.conf
mv /tmp/ospos_apache.conf /etc/apache2/sites-available/ospos.conf
a2ensite ospos.conf
a2enmod rewrite
echo "ServerName ospos.suaseclab.de" >> /etc/apache2/apache2.conf
systemctl restart apache2

# running database.sql to setup databases for ospos
mysql -u root -e "USE ospos; source /var/www/html/app/Database/database.sql;"

# first time login for first data migration
curl -s -b /tmp/jar -c /tmp/jar -d "username=admin" -d "password=pointofsale" -d "honeypot="   http://localhost/login -o /dev/null -w "Login result: %{http_code} %{redirect_url}\n"
rm -f /tmp/jar