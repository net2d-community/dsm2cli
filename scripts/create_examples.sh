#!/usr/bin/env bash

set -e

BASE_DIR="examples"

echo "Criando diretórios..."
mkdir -p ${BASE_DIR}/cisco
mkdir -p ${BASE_DIR}/huawei
mkdir -p ${BASE_DIR}/juniper

############################################
# CISCO
############################################

cat > ${BASE_DIR}/cisco/uc1_access.json << 'EOF'
{
  "device": {
    "manufacturer": "Cisco",
    "model": "2960G-48TC-L",
    "platform": "IOS 15.2(1)E2",
    "name": "sw-cisco-01"
  },
  "dsm": {
    "interface": {
      "name": "GigabitEthernet1/0/2",
      "description": "host-access experimento",
      "mode": "access",
      "enabled": true,
      "untagged_vlan": {
        "vid": 20,
        "name": "experimento"
      }
    }
  }
}
EOF

cat > ${BASE_DIR}/cisco/uc2_trunk_native.json << 'EOF'
{
  "device": {
    "manufacturer": "Cisco",
    "model": "2960G-48TC-L",
    "platform": "IOS 15.2(1)E2",
    "name": "sw-cisco-01"
  },
  "dsm": {
    "interface": {
      "name": "GigabitEthernet1/0/1",
      "description": "lab-ger trunk",
      "mode": "tagged",
      "enabled": true,
      "tagged_vlans": [
        { "vid": 20, "name": "experimento" },
        { "vid": 99, "name": "laboratorio" }
      ],
      "untagged_vlan": {
        "vid": 10,
        "name": "gerencia"
      }
    }
  }
}
EOF

cat > ${BASE_DIR}/cisco/uc3_svi_ipv4.json << 'EOF'
{
  "device": {
    "manufacturer": "Cisco",
    "model": "2960G-48TC-L",
    "platform": "IOS 15.2(1)E2",
    "name": "sw-cisco-01"
  },
  "dsm": {
    "interface": {
      "name": "Vlan10",
      "description": "gateway gerencia",
      "enabled": true,
      "ipv4": {
        "address": "192.168.10.1",
        "prefix_length": 24
      }
    }
  }
}
EOF

############################################
# HUAWEI
############################################

cat > ${BASE_DIR}/huawei/uc1_access.json << 'EOF'
{
  "device": {
    "manufacturer": "Huawei",
    "model": "S5735-L48T4X-A1",
    "platform": "VRP 8 YunShan V600R024C00SPC500",
    "name": "sw-huawei-01"
  },
  "dsm": {
    "interface": {
      "name": "GigabitEthernet0/0/2",
      "description": "host-access experimento",
      "mode": "access",
      "enabled": true,
      "untagged_vlan": {
        "vid": 20,
        "name": "experimento"
      }
    }
  }
}
EOF

cat > ${BASE_DIR}/huawei/uc2_trunk_native.json << 'EOF'
{
  "device": {
    "manufacturer": "Huawei",
    "model": "S5735-L48T4X-A1",
    "platform": "VRP 8 YunShan V600R024C00SPC500",
    "name": "sw-huawei-01"
  },
  "dsm": {
    "interface": {
      "name": "GigabitEthernet0/0/1",
      "description": "lab-ger trunk",
      "mode": "tagged",
      "enabled": true,
      "tagged_vlans": [
        { "vid": 20, "name": "experimento" },
        { "vid": 99, "name": "laboratorio" }
      ],
      "untagged_vlan": {
        "vid": 10,
        "name": "gerencia"
      }
    }
  }
}
EOF

cat > ${BASE_DIR}/huawei/uc3_svi_ipv4.json << 'EOF'
{
  "device": {
    "manufacturer": "Huawei",
    "model": "S5735-L48T4X-A1",
    "platform": "VRP 8 YunShan V600R024C00SPC500",
    "name": "sw-huawei-01"
  },
  "dsm": {
    "interface": {
      "name": "Vlanif10",
      "description": "gateway gerencia",
      "enabled": true,
      "ipv4": {
        "address": "192.168.10.1",
        "prefix_length": 24
      }
    }
  }
}
EOF

############################################
# JUNIPER
############################################

cat > ${BASE_DIR}/juniper/uc1_access.json << 'EOF'
{
  "device": {
    "manufacturer": "Juniper",
    "model": "EX2200-C-12P-2G",
    "platform": "Junos 15.1R7.9",
    "name": "sw-juniper-01"
  },
  "dsm": {
    "interface": {
      "name": "ge-0/0/2",
      "description": "host-access experimento",
      "mode": "access",
      "enabled": true,
      "untagged_vlan": {
        "vid": 20,
        "name": "experimento"
      }
    }
  }
}
EOF

cat > ${BASE_DIR}/juniper/uc2_trunk_native.json << 'EOF'
{
  "device": {
    "manufacturer": "Juniper",
    "model": "EX2200-C-12P-2G",
    "platform": "Junos 15.1R7.9",
    "name": "sw-juniper-01"
  },
  "dsm": {
    "interface": {
      "name": "ge-0/0/1",
      "description": "lab-ger trunk",
      "mode": "tagged",
      "enabled": true,
      "tagged_vlans": [
        { "vid": 20, "name": "experimento" },
        { "vid": 99, "name": "laboratorio" }
      ],
      "untagged_vlan": {
        "vid": 10,
        "name": "gerencia"
      }
    }
  }
}
EOF

cat > ${BASE_DIR}/juniper/uc3_irb_ipv4.json << 'EOF'
{
  "device": {
    "manufacturer": "Juniper",
    "model": "EX2200-C-12P-2G",
    "platform": "Junos 15.1R7.9",
    "name": "sw-juniper-01"
  },
  "dsm": {
    "interface": {
      "name": "irb.10",
      "description": "gateway gerencia",
      "enabled": true,
      "ipv4": {
        "address": "192.168.10.1",
        "prefix_length": 24
      }
    }
  }
}
EOF

echo "Estrutura criada com sucesso em ${BASE_DIR}/"
