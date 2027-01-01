#!/usr/bin/env python3
"""Draw a diagram from a spec:  arko.py [--keep] [--no-png] [--style NAME] [--out-dir DIR] spec.txt | diagram.svg ...
Run it with no argument for every option. The work is in spec.py, which Python keeps compiled between runs."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from spec import main
main(sys.argv[1:])
