variable "ssh_password" {
  type    = string
  default = "odyssey"
}

variable "output_directory" {
  type    = string
  default = "build-suasploitable-ospos"
}

source "qemu" "suasploitable-ospos" {
    iso_url         = "https://cdimage.debian.org/mirror/cdimage/archive/12.14.0/amd64/iso-cd/debian-12.14.0-amd64-netinst.iso"
    iso_checksum    = "adfcbb50782af99d457467f9b38c9e0fb3b1b6e211e0202f099aa58874b3f923"
    output_directory = "${var.output_directory}"
    shutdown_command = "echo '${var.ssh_password}' | sudo -S /sbin/shutdown -hP now"
    disk_size       = "40G"
    format          = "qcow2"
    cpus            = "4"
    memory          = "4096"
    accelerator     = "kvm"
    http_directory  = "http"
    http_port_min   = "9100"
    http_port_max   = "9110"
    ssh_username    = "odyssey"
    ssh_password    = "${var.ssh_password}"
    ssh_timeout     = "60m"
    host_port_min   = "2100"
    host_port_max   = "2110"
    vm_name         = "suasploitable_ospos.qcow2"
    net_device      = "virtio-net"
    disk_interface  = "virtio"
    boot_wait       = "5s"
    headless        = "true"
    boot_command = [
        "<down><tab>",
        "preseed/url=http://{{ .HTTPIP }}:{{ .HTTPPort }}/suasploitable-ospos-preseed.cfg ",
        "language=en locale=en_US.UTF-8 ",
        "country=DE keymap=de ",
        "hostname=debian domain=example.com ",
       "<enter><wait>"]
}

build {
    sources = ["source.qemu.suasploitable-ospos"]

    provisioner "shell" {
        execute_command = "echo '${var.ssh_password}' | sudo -S env {{ .Vars }} {{ .Path }}"
        inline          = ["echo installer works", "hostnamectl"]
    }
}