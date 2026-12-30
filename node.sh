printf '  \e[36mLab 02 • Advanced\e[0m   Simulated nodes and rollouts\n\n'
ssh(){
  case "$1" in
    worker-1|worker-2)
      if [[ $# == 1 ]]; then
        LAB_NODE="$1" bash --rcfile /tools/bashrc -i
      else
        /tools/kubectl __node "$@"
      fi ;;
    *) echo 'Lab nodes: worker-1, worker-2'; return 1 ;;
  esac
}
if [[ -n $LAB_NODE ]]; then
  PS1="root@$LAB_NODE:~# "
  sudo(){ "$@"; }
  apt(){ /tools/kubectl __node "$LAB_NODE" apt "$@"; }
  apt-get(){ apt "$@"; }
  apt-mark(){ /tools/kubectl __node "$LAB_NODE" apt-mark "$@"; }
  kubeadm(){ /tools/kubectl __node "$LAB_NODE" kubeadm "$@"; }
  kubelet(){ /tools/kubectl __node "$LAB_NODE" kubelet "$@"; }
  systemctl(){ /tools/kubectl __node "$LAB_NODE" systemctl "$@"; }
  hostname(){ echo "$LAB_NODE"; }
fi
