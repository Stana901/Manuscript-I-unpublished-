# -*- coding: utf-8 -*-
"""
Spyder Editor

This is a temporary script file.
"""



import pandas as pd
import collections
from collections import Counter
import matplotlib.pyplot as plt
import numpy as np
import math
import openpyxl 


# Define the file path with proper f-string syntax
file_path = f'M:/Gr_Wenger/Stana Burger/20250415_Experiment108_TCKellyMCF7/HeterogeneityGraphs/HeterogeneityGraph_POLR2A_Exon_16h.xlsx'
df = pd.read_excel(file_path, engine='openpyxl')

def count_occurrences(mrna_expression):
    occurrences = {}
    for nr in mrna_expression:
        if nr in occurrences.keys():
            occurrences[nr] = occurrences[nr] + 1
        else:
            occurrences[nr] = 1
    return occurrences


mRNA = list(round(df['POLR2A/MeanPOLR2A'],2))

mRNA

occ = count_occurrences(mRNA)
occ
for key, value in occ.items():
    print(f"{key}; {value}")

    