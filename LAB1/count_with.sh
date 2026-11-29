#!/usr/bin/env bash

if [ "$#" -ne 2 ] || [ -z "$1" ] || [ ! -f "$2" ] || [ ! -r "$2" ]; then
    echo "Error: invalid arguments. Usage: $0 <search_string> <readable_file>" >&2
    exit 1
fi

grep -Fc -- "$1" "$2"
