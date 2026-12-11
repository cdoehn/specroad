"""Derive Bash command and option candidates from the installed CLI registry."""
from collections import defaultdict
from shlex import quote

from specroad.cli.commands import builtin_registry


def bash_completion():
    registry = builtin_registry()
    choices = defaultdict(set)
    takes_value = set()
    for command in registry.commands:
        options = [opt for variant in (command, *registry.variants(command)) for opt in variant.options]
        takes_value.update(opt.flag for opt in options if opt.takes_value)
        for route in (command.words, *command.aliases):
            for i, word in enumerate(route):
                choices[' '.join(route[:i])].add(word)
            choices[' '.join(route)].update(opt.flag for opt in options)
    for words in choices.values():
        words.add('--help')
    cases = '\n'.join('    ' + quote(route) + ') candidates=' + quote(' '.join(sorted(options))) + ' ;;'
                      for route, options in sorted(choices.items()))
    return '''_specroad_complete() {
  local route="" word candidates="" skip=0 i item
  local current="${COMP_WORDS[COMP_CWORD]}"
  COMPREPLY=()
  for ((i=1; i<COMP_CWORD; i++)); do
    word="${COMP_WORDS[i]}"
    if ((skip)); then skip=0; continue; fi
    case "$word" in
      ''' + '|'.join(sorted(takes_value)) + ''') skip=1; continue ;;
      -*) continue ;;
    esac
    route="${route:+$route }$word"
  done
  ((skip)) && return 0
  case "$route" in
''' + cases + '''
  esac
  for item in $candidates; do
    [[ $item == "$current"* ]] && COMPREPLY+=("$item")
  done
  return 0
}
complete -o default -F _specroad_complete specroad
'''
