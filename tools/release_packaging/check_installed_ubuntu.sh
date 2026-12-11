#!/bin/bash
# Runs as root only inside a fresh, disconnected Ubuntu test container.
set -euo pipefail
shopt -s nullglob
. /etc/os-release
mode=$1
as_operator() { runuser -u operator -- env HOME=/home/operator "$@"; }
apt_opts=(-o Acquire::Languages=none -o Acquire::Retries=0)
mkdir -p /tmp/empty-sources
apt_opts+=(-o Dir::Etc::sourcelist=/dev/null -o Dir::Etc::sourceparts=/tmp/empty-sources)
apt_local() { apt-get "${apt_opts[@]}" "$@"; }
if [[ $mode == apt ]]; then
  install -m 0644 /site/specroad-archive-keyring.gpg /usr/share/keyrings/specroad.gpg
  printf 'deb [arch=amd64 signed-by=/usr/share/keyrings/specroad.gpg] file:/site %s main\n' "$VERSION_CODENAME" \
    > /tmp/empty-sources/specroad.list
  apt_local update
  mapfile -t all < <(find "/site/pool/$VERSION_CODENAME" -name '*.deb' | sort -V)
  (( ${#all[@]} >= 1 ))
  current=${all[-1]}
  previous=("${all[@]:0:${#all[@]}-1}")
else
  current_set=(/assets/specroad_*ubuntu"$VERSION_ID".1_amd64.deb)
  (( ${#current_set[@]} == 1 ))
  current=${current_set[0]}
  previous=(/previous/specroad_*ubuntu"$VERSION_ID".1_amd64.deb)
fi
version=$(dpkg-deb -f "$current" Version)
install_deb() {
  local deb=$1 expected
  expected=$(dpkg-deb -f "$deb" Version)
  if [[ $mode == apt ]]; then
    apt_local install -y "specroad=$expected"
  else
    apt_local install -y "$deb"
  fi
  [[ $(dpkg-query -W -f='${Version}' specroad) == "$expected" ]]
}
if (( ${#previous[@]} )); then install_deb "${previous[-1]}"; else install_deb "$current"; fi
as_operator bash -euc '
  mkdir "$HOME/checkout"
  cd "$HOME/checkout"
  git init -q
  specroad init project
  git add --all
  git -c user.name="Package check" -c user.email=fixture@example.invalid commit -qm fixture
  specroad validate --strict --project "$HOME/checkout/project"
'
snapshot() {
  (cd /home/operator/checkout/project && find . -type f -print0 | sort -z | xargs -0r sha256sum)
}
snapshot > /tmp/project-before
if (( ${#previous[@]} )); then
  dpkg --compare-versions "$version" gt "$(dpkg-deb -f "${previous[-1]}" Version)"
  install_deb "$current"
  snapshot | cmp /tmp/project-before -
fi
if [[ $mode == apt ]]; then
  mkdir -m 0777 /tmp/retrieved
  (cd /tmp/retrieved && apt_local download "specroad=$version" && cmp ./*.deb "$current")
fi
as_operator specroad version --format json | /usr/bin/python3 -c \
  'import json,sys; assert json.load(sys.stdin)["result"]["program_version"] == sys.argv[1]' "${version%%-*}"
as_operator bash /proof/check_installed_transport.sh
as_operator bash -ec 'source /usr/share/bash-completion/completions/specroad; COMP_WORDS=(specroad proposal ch); COMP_CWORD=2; _specroad_complete; [[ " ${COMPREPLY[*]} " == *" change "* ]]'
gzip -t /usr/share/man/man1/specroad.1.gz /usr/share/doc/specroad/README.md.gz
test -s /usr/share/doc/specroad/copyright
test -s /usr/share/doc/specroad/licenses/PatchHarbor.txt
apt_local purge -y specroad
test ! -e /usr/bin/specroad
snapshot | cmp /tmp/project-before -
