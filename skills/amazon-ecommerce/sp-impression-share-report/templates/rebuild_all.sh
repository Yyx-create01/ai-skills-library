#!/bin/bash
cd "$(dirname "$0")"
/usr/bin/python3 build_figures.py && /usr/bin/python3 qa_render.py build_figures.py JOBS_QA
