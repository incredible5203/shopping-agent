import os, sys, runpy
sys.argv = [sys.argv[0]] + sys.argv[1:]
os.environ['THRESH'] = '0'
