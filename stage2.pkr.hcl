variable "ssh_password" {
  type    = string
  default = "TH3P455W0RD"
}

variable "output_directory" {
  type    = string
  default = "build-stage2-privesc"
}

source "qemu" "stage2-privesc" {
  iso_url          = "https://cdimage.debian.org/mirror/cdimage/archive/12.14.0/amd64/iso-cd/debian-12.14.0-amd64-netinst.iso"
  iso_checksum     = "sha256:adfcbb50782af99d457467f9b38c9e0fb3b1b6e211e0202f099aa58874b3f923"
  output_directory = "${var.output_directory}"
  shutdown_command = "echo '${var.ssh_password}' | sudo -S /sbin/shutdown -hP now"
  disk_size        = "25G"
  format           = "qcow2"
  cpus             = "2"
  memory           = "2048"
  accelerator      = "kvm"
  http_directory   = "http"
  http_port_min    = "9000"
  http_port_max    = "9010"
  ssh_username     = "laboratory"
  ssh_password     = "${var.ssh_password}"
  ssh_timeout      = "60m"
  host_port_min    = "2000"
  host_port_max    = "2010"
  vm_name          = "stage2_privesc.qcow2"
  net_device       = "virtio-net"
  disk_interface   = "virtio"
  boot_wait        = "5s"
  headless         = "true"
  boot_command = [
    "<down><tab>",
    "preseed/url=http://{{ .HTTPIP }}:{{ .HTTPPort }}/preseed.cfg ",
    "language=en locale=en_US.UTF-8 ",
    "country=US keymap=us ",
    "hostname=stage2-privesc domain=dv-campus.local ",
    "<enter><wait>"
  ]
}

build {
  sources = ["source.qemu.stage2-privesc"]

  provisioner "shell" {
    environment_vars = ["DEBIAN_FRONTEND=noninteractive"]
    execute_command  = "echo '${var.ssh_password}' | sudo -S env {{ .Vars }} {{ .Path }}"
    scripts = [
      "scripts/stage2.sh"
    ]
  }

  provisioner "file" {
    source      = "/tmp/flags.txt"
    destination = "${var.output_directory}/flags.txt"
    direction   = "download"
  }
}
