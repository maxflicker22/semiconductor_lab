
import matplotlib.pyplot as plt
import pyvisa as visa
import numpy as np
from time import sleep
import datetime
import csv
import math

#for use of ELABFTW
import os
import elabapi_python
import eLabFTW_config_api2_semilab as eLab

rm = visa.ResourceManager()
        
rso = rm.open_resource('TCPIP::129.27.158.75::INSTR')

rso.write('FORMat ASC,0')


gain = 1E8 # V/A
timebase = 2E-3
f = 16*5/(12*timebase) # measurement frequency 
print(f"Frequency: {f}")
Keithley_3390 = rm.open_resource('USB::0x05E6::0x3390::1421720::INSTR')

# set up the function generator
Keithley_3390.write('OUTPut OFF')         # disable output
Keithley_3390.write('FUNCtion SINusoid') # Function types :{SINusoid | SQUare | RAMP | PULSe | NOISe | DC | USER }
Keithley_3390.write('VOLTage:UNIT Vpp')  # {Vpp | Vrms | dBm}
Keithley_3390.write('VOLTage 100 mV')       # mV or V
Keithley_3390.write('FREQuency '+str(f)+' Hz') 
Keithley_3390.write('OUTPut ON')         # enable output
sleep(3) # wait for the waveform generator to settle


header1 = rso.query('CHANnel1:DATA:HEADer?')
print('channel1: start time, stop time, number of points, measurements per point: '+header1)
header1_list = header1.split(',')
header1_numerical = [float(s.strip()) for s in header1_list if s.strip()]
start_time=header1_numerical[0]
stop_time=header1_numerical[1]
points=int(header1_numerical[2])
timeaxis = np.linspace(start_time,stop_time, num=points)

sine = np.empty(points)
cosine = np.empty(points)

C = []

# fit for gain = 1E4
# impedance 1MOhms
#Phase fit
ap = 6.31139424698016e-07
bp = 0.006292706156340964
cp = -87.39258432282763
#Z f# Z = az*f*f + bz*f +cz
# phase = ap*f*f + bp*f +cpit
az = 54.42976525907025
bz = -108815.33315637018
cz = 59351324.828417376

    
VR = np.linspace(-4.9,0.5, num=20) # the reverse bias voltages

for nr in range(points):
    sine[nr]=math.sin(2*math.pi*f*timeaxis[nr])
    cosine[nr]=math.cos(2*math.pi*f*timeaxis[nr])

for x in VR:
    Keithley_3390.write('VOLTage:OFFSet '+str(x)+' V')  # mV or V

    sleep(3) # wait for the oscilloscope to settle
    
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
    as1 = 2*np.trapz(in_phase1,timeaxis)/(stop_time-start_time)
    ac1 = 2*np.trapz(out_phase1,timeaxis)/(stop_time-start_time)
    amp1 = math.sqrt(as1*as1 + ac1*ac1)
    phase1 = math.atan2(ac1,as1)

    in_phase2 = sine*data2_np
    out_phase2 = cosine*data2_np
    as2 = 2*np.trapz(in_phase2,timeaxis)/(stop_time-start_time)
    ac2 = 2*np.trapz(out_phase2,timeaxis)/(stop_time-start_time)
    amp2 = math.sqrt(as2*as2 + ac2*ac2)
    phase2 = math.atan2(ac2,as2)
    
    A = cz/(az*f*f + bz*f + cz)
    PA = (ap*f*f + bp*f + cp)
    Zi = amp1*gain*A/amp2
    C.append(1/(2*math.pi*f*Zi))
    
Keithley_3390.write('OUTPut OFF') 
Keithley_3390.close() 
rso.close()   
rm.close()

""" ******* For saving the data ******** """

#some suggestions for improvement of the data saving
    #the file name should identify the file uniquely
    #therefore specifying for example the voltage range, and the
    #type of characteristic (U/I, U/R, etc...) is suggested

# Create unique filenames for saving the data
time_for_name = datetime.datetime.now().strftime("%Y_%m_%d_%H%M%S")
filename_csv = 'cv_LED_' + time_for_name +'.csv'
filename_pdf = 'cv_LED_' + time_for_name +'.pdf'

#initializing a CSV file, to which the measurement data will be written - if this script is used to measure another characteristic than the U/I curve, this has to be changed
# Header for csv
with open(filename_csv, 'a') as csvfile:
        writer = csv.writer(csvfile, delimiter=';',  lineterminator='\n')
        writer.writerow(["V","C"])
        
for nr in range(np.size(VR)):
    with open(filename_csv, 'a') as csvfile:
        writer = csv.writer(csvfile, delimiter=';',  lineterminator='\n')
        writer.writerow([VR[nr],C[nr]])

""" ******* For plotting the data ******** """


plt.plot(VR,C)
plt.xlabel('V', fontsize=14)
plt.ylabel('C', fontsize=14)
plt.tick_params(labelsize = 14)
#plt.show()
plt.savefig(filename_pdf)

""" ********** saving to elabFTW  ******* """

exp_title = "YellowLED CV"
elab_manager = eLab.Helper_elabftw()
experiment_ID = elab_manager.set_experiment(exp_title)

# prepare to upload this script
filename_scr = __file__

# consider all data files that were generated
elab_manager.upload_file(experiment_ID, filename_csv)
elab_manager.upload_file(experiment_ID, filename_pdf)
elab_manager.upload_file(experiment_ID, filename_scr)




    