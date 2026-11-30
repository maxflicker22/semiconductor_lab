#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri Nov 27 13:25:27 2026

@author: allgemein
"""

import matplotlib.pyplot as plt
import pyvisa as visa
import numpy as np
from time import sleep
import datetime
import csv
import math
from scipy.optimize import curve_fit

#for use of ELABFTW
import os
import elabapi_python
import eLabFTW_config_api2_semilab as eLab

experiment_title = "Impedance LED"

rm = visa.ResourceManager()
        
rso = rm.open_resource('TCPIP::129.27.158.75::INSTR')

Keithley_3390 = rm.open_resource('USB::0x05E6::0x3390::1421720::INSTR')

# set up the function generator
Keithley_3390.write('OUTPut OFF')         # disable output
Keithley_3390.write('FUNCtion SINusoid') # Function types :{SINusoid | SQUare | RAMP | PULSe | NOISe | DC | USER }
Keithley_3390.write('FREQuency 10 kHz')   # frequency {uHz | mHz | Hz | kHz | MHz}    1uHz < f < 50 MHz
Keithley_3390.write('VOLTage:UNIT Vpp')  # {Vpp | Vrms | dBm}
Keithley_3390.write('VOLTage 100 mV')       # mV or V
Keithley_3390.write('VOLTage:OFFSet 400 mV')  # mV or V
Keithley_3390.write('OUTPut ON')         # enable output

rso.write('FORMat ASC,0')

header1 = rso.query('CHANnel1:DATA:HEADer?')
print('channel1: start time, stop time, number of points, measurements per point: '+header1)
header1_list = header1.split(',')
header1_numerical = [float(s.strip()) for s in header1_list if s.strip()]
start_time=header1_numerical[0]
stop_time=header1_numerical[1]
points=int(header1_numerical[2])  # number of data points in the time series
timeaxis = np.linspace(start_time,stop_time, num=points)

sine = np.empty(points)
cosine = np.empty(points)
Z = []
phi = []
phi_fit = []
C = []
freq = []
# test capacitor
timebase = 2e-3  # TB from upper-left corner of the oscilloscope
gain = 1E08 # V/A from the transimpedance amplifier
f0 = 1/(12*timebase)
nf = 30  # number of frequencies that are used

for x in range(nf):

    f = (x+2)/(12*timebase) + f0 # frequency
    Keithley_3390.write('FREQuency '+str(f)+' Hz')
    
    for nr in range(points):
        sine[nr]=math.sin(2*math.pi*f*timeaxis[nr])
        cosine[nr]=math.cos(2*math.pi*f*timeaxis[nr])

    sleep(2) # wait for the oscilloscope to settle
    
    data1 = rso.query('CHANnel1:DATA?')
    string_list = data1.split(',')
    numerical_list = [float(s.strip()) for s in string_list if s.strip()]
    data1_np = np.array(numerical_list)

    data2 = rso.query('CHANnel2:DATA?')
    string_list = data2.split(',')
    numerical_list = [float(s.strip()) for s in string_list if s.strip()]
    data2_np = np.array(numerical_list)

    in_phase1 = sine*data1_np
    out_phase1 = cosine*data1_np
    as1 = 2*np.trapz(in_phase1,timeaxis)/(stop_time-start_time)  #integrate sine * V1
    ac1 = 2*np.trapz(out_phase1,timeaxis)/(stop_time-start_time)  #integrate cosine * V1
    amp1 = math.sqrt(as1*as1 + ac1*ac1)
    phase1 = math.atan2(ac1,as1)

    in_phase2 = sine*data2_np
    out_phase2 = cosine*data2_np
    as2 = 2*np.trapz(in_phase2,timeaxis)/(stop_time-start_time)  #integrate sine * V2
    ac2 = 2*np.trapz(out_phase2,timeaxis)/(stop_time-start_time)  #integrate cosine * V2
    amp2 = math.sqrt(as2*as2 + ac2*ac2)
    phase2 = math.atan2(ac2,as2)
    
    Zi = amp1*gain/amp2
    Z.append(Zi)
    phi.append((phase1 - phase2)*180/math.pi)
    freq.append(f)
    C.append(1/(2*math.pi*f*Zi))  # only relevant when measuring a capacitor

rso.close()   
rm.close()

# fit the impedance measurements to a parabola
def fit_Z(x, a,b,c,d):
    return (a*x*x + b*x + c)#/x

# fit the phase measurements to a parabola
def fit_phase(x, a,b,c):
    return a*x*x + b*x + c

freqaxis = np.linspace(f0,nf/(timebase*12), num=300)

# Karin modifier for resistance
# popt, pcov = curve_fit(fit_Z, freq, Z)
ini_params4fit = [0,np.mean(Z),0,0]
popt, pcov = curve_fit(fit_Z, freq, Z, p0= ini_params4fit)
print('# fit for gain = '+str(gain))
print('# Z fit')
print('az = '+str(popt[0])+'  bz = '+str(popt[1])+'  cz = '+str(popt[2]))
Z_fit = (popt[0]*freqaxis*freqaxis + popt[1]*freqaxis + popt[2])#/freqaxis

print('Impedance correction coefficients')
print('az = '+str(popt[0]))
print('bz = '+str(popt[1]))
print('cz = '+str(popt[2]))

popt, pcov = curve_fit(fit_phase, freq, phi)
print('#phase fit')
print('ap = '+str(popt[0])+'  bp = '+str(popt[1])+'  cp = '+str(popt[2]))
phi_fit = popt[0]*freqaxis*freqaxis + popt[1]*freqaxis + popt[2]
print('Phase correction coefficients')
print('ap = '+str(popt[0]))
print('bp = '+str(popt[1]))
print('cp = '+str(popt[2]))

""" ******* For saving the data ******** """

# Create unique filenames for saving the data
time_for_name = datetime.datetime.now().strftime("%Y_%m_%d_%H%M%S")
filename_csv = experiment_title + time_for_name +'.csv'
filename_pdf = experiment_title + time_for_name +'.pdf'

#initializing a CSV file, to which the measurement data will be written - if this script is used to measure anothcharacteristic than the U/I curve, this has to be changed
# Header for csv
with open(filename_csv, 'a') as csvfile:
        writer = csv.writer(csvfile, delimiter=';',  lineterminator='\n')
        writer.writerow(["frequency,","Z", "phase"])
        
for nr in range(nf):
    with open(filename_csv, 'a') as csvfile:
        writer = csv.writer(csvfile, delimiter=';',  lineterminator='\n')
        writer.writerow([freq[nr],Z[nr], phi[nr]])
        
""" ******* For plotting the data ******** """

fig, ax1 = plt.subplots()

color = 'tab:red'
ax1.set_xlabel('frequency')
ax1.set_ylabel('Z', color=color)
ax1.plot(freq, Z, color=color)
ax1.plot(freqaxis, Z_fit, color=color, linestyle='dashed')
ax1.tick_params(axis='y', labelcolor=color)
#ax1.set_yscale('log')

ax2 = ax1.twinx()  # instantiate a second Axes that shares the same x-axis
color = 'tab:blue'
ax2.set_ylabel('phase', color=color)
ax2.plot(freq, phi, color=color)
ax2.plot(freqaxis, phi_fit, color=color, linestyle='dashed')
ax2.tick_params(axis='y', labelcolor=color)

fig.tight_layout()  # otherwise the right y-label is slightly clipped
#plt.show()
plt.savefig(filename_pdf)

plt.figure()
plt.plot(freq, C, label='LED-C(f)')
plt.hlines(np.mean(C), freq[0], freq[-1],color='r', linestyles='--', label=f'Mean LED-C(f) = {np.mean(C):.4e}')
plt.legend()
plt.savefig(experiment_title+'.png')
plt.show()

# Connect to eLab 

elab_manager = eLab.Helper_elabftw()
experiment_ID = elab_manager.set_experiment(experiment_title)
print(experiment_ID)

# Upload files to eLab
filename_scr = __file__
elab_manager.upload_file(experiment_ID, filename_csv)
elab_manager.upload_file(experiment_ID, filename_pdf)
elab_manager.upload_file(experiment_ID, filename_scr)
    
