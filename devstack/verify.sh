#!/usr/bin/env bash
set -eo pipefail
cd "${1:-/opt/stack/devstack}"
source openrc admin admin >/dev/null
printf 'Keystone identity API\n'
openstack token issue -f value -c expires >/dev/null
printf 'Keystone token issue: passed (token omitted).\n'
printf 'Compute services\n'
openstack compute service list -f json | jq -e 'any(.[]; .Binary == "nova-compute" and .State == "up")' >/dev/null
printf 'Nova compute reports UP.\n'
network=integration-devstack-private
subnet=integration-devstack-subnet
vm=integration-devstack-cirros
flavor=integration-devstack-tiny
openstack network show "$network" >/dev/null 2>&1 || openstack network create "$network" >/dev/null
if ! openstack subnet show "$subnet" >/dev/null 2>&1; then
  openstack subnet create --network "$network" --subnet-range 192.168.239.0/24 "$subnet" >/dev/null
fi
openstack subnet show "$subnet" -c cidr -c enable_dhcp -f json
openstack flavor show "$flavor" >/dev/null 2>&1 || openstack flavor create --ram 192 --disk 1 --vcpus 1 "$flavor" >/dev/null
image=$(openstack image list --status active -f json | jq -er '[.[] | select(.Name | test("cirros"; "i"))][0].ID')
if ! openstack server show "$vm" >/dev/null 2>&1; then
  openstack server create --flavor "$flavor" --image "$image" --network "$network" "$vm" >/dev/null
fi
for attempt in $(seq 1 36); do
  state=$(openstack server show "$vm" -f value -c status)
  if [ "$state" = ACTIVE ]; then break; fi
  if [ "$state" = ERROR ]; then
    openstack server show "$vm" -f json -c status -c fault
    exit 1
  fi
  sleep 5
done
test "$state" = ACTIVE
server=$(openstack server show "$vm" -f json -c status -c addresses -c name)
jq -e '.status == "ACTIVE" and (.addresses | tostring | contains("192.168.239."))' <<< "$server" >/dev/null
printf 'CirrOS instance status ACTIVE with a Neutron address.\n'
jq -n --arg checked_utc "$(date -u +%FT%TZ)" --arg commit "$(git rev-parse HEAD)" --argjson instance "$server" \
  '{checked_utc:$checked_utc,devstack_revision:$commit,keystone:"passed",nova_compute:"up",neutron_subnet:"192.168.239.0/24",instance:$instance}'
