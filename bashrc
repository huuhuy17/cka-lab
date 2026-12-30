export EDITOR=vi
alias k=kubectl
alias ll='ls -lah'
PS1='\[\e[1;32m\]candidate@cka\[\e[0m\]:\[\e[1;34m\]\w\[\e[0m\]$ '
printf '\n\e[1;34m'
cat <<'ART'
  _  __      _          _          _
 | |/ /_   _| |__   ___| |    __ _| |__
 | ' /| | | | '_ \ / _ \ |   / _` | '_ \
 | . \| |_| | |_) |  __/ |__| (_| | |_) |
 |_|\_\\__,_|_.__/ \___|_____\__,_|_.__/
ART
printf '\e[0m\n  \e[1mCKA Practice Environment\e[0m\n\n  Context    \e[36mcka-lab\e[0m\n  Alias      \e[36mk → kubectl\e[0m\n  Editors    \e[36mvi, nano\e[0m\n\n  Run \e[33mk help\e[0m to list supported commands.\n\n'
bind 'set show-all-if-ambiguous on'
bind '"\C-i": complete'
_kube_complete(){
  local cur="${COMP_WORDS[COMP_CWORD]}" prev="${COMP_WORDS[COMP_CWORD-1]}"
  local -a args=("${COMP_WORDS[@]:1:COMP_CWORD-1}")
  local item prefix=""
  COMPREPLY=()
  if [[ $prev == --filename || ( $prev == -f && " ${COMP_WORDS[*]} " != *" logs "* ) ]]; then
    compopt -o filenames
    mapfile -t COMPREPLY < <(compgen -f -- "$cur")
    return
  fi
  # Readline splits --namespace=prod and deployment/web differently.
  if [[ $cur == = ]]; then
    cur=""
  elif [[ $prev == = ]]; then
    unset 'args[-1]'
  elif [[ $cur == */* ]]; then
    prefix="${cur%%/*}/"
    args+=("${cur%%/*}")
    cur="${cur#*/}"
  fi
  while IFS= read -r item; do
    [[ $item == "$cur"* ]] && COMPREPLY+=("$prefix$item")
  done < <(/tools/kubectl __complete "${args[@]}" "$cur")
  if [[ ${#COMPREPLY[@]} == 1 && ${COMPREPLY[0]} == --* ]]; then
    case ${COMPREPLY[0]} in
      --help|--current|--overwrite|--show-labels|--no-headers|--all-namespaces|--follow|--previous|--prefix|--all-pods|--all-containers) ;;
      *) COMPREPLY[0]+="="; compopt -o nospace ;;
    esac
  fi
  return 0
}
complete -F _kube_complete k kubectl
which(){ type -P "$@"; }
if [[ $CKA_ADVANCED == 1 ]]; then source /tools/node.sh; fi
