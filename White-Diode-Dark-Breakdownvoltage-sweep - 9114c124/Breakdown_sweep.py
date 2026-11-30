from KeithleyV15 import SMU26xx
import matplotlib.pyplot as plt
import time
import datetime
import csv
import numpy as np

#libraries to handle ElabFTW
import os
import elabapi_python
import eLabFTW_config_api2_semilab as eLab
from elabapi_python.rest import ApiException

"""
EXAMPLE: characteristic curve of a diode

Schematic:

    --------------
    |            |
  -----         -|-
  | A | SMU     \|/
  -----         -|-
    |            |
    --------------

"""
# Connect to eLab and create an experiment
experiment_title = "White Diode Dark Breakdownvoltage-sweep"
elab_manager = eLab.Helper_elabftw()
experiment_ID = elab_manager.set_experiment(experiment_title)
""" ******* Connect to the Sourcemeter ******** """

# initialize the Sourcemeter and connect to it
# you may need to change the IP address depending on which sourcemeter you are using
sm = SMU26xx("TCPIP0::129.27.158.188::inst0::INSTR")

# get one channel of the Sourcemeter (we only need one for this measurement)
smu = sm.get_channel(sm.CHANNEL_A)
smu_b = sm.get_channel(sm.CHANNEL_B)
""" ******* Configure the SMU Channel A ******** """

# reset to default settings
smu.reset()
cur_lim = 1e-5
vol_lim = 200
# setup the operation mode
smu.set_mode_voltage_source()
# set the voltage and current parameters
smu.set_voltage_range(vol_lim)
smu.set_voltage_limit(vol_lim)
smu.set_voltage(0)
smu.set_current_range(cur_lim)
smu.set_current_limit(cur_lim)
smu.set_current(0)

# channel b setup
smu_b.reset()
# setup the operation mode
smu_b.set_mode_voltage_source()
# set the voltage and current parameters

smu_b.set_voltage_range(vol_lim)
smu_b.set_voltage_limit(vol_lim)
smu_b.set_voltage(0)
smu_b.set_current_range(cur_lim)
smu_b.set_current_limit(cur_lim)
smu_b.set_current(0)

""" ******* For saving the data ******** """
#experiment_title = 'V_RedDiode_Dark_02'
# Create unique filenames for saving the data
time_for_name = datetime.datetime.now().strftime("%Y_%m_%d_%H%M%S")
filename_csv = experiment_title + time_for_name +'.csv'
filename_pdf = experiment_title + time_for_name +'.pdf'

# Header for csv
with open(filename_csv, 'a') as csvfile:
        writer = csv.writer(csvfile, delimiter=';',  lineterminator='\n')
        writer.writerow(["Voltage / V", "Current / A"])

""" ******* Make a voltage-sweep and do some measurements ******** """

# define sweep parameters
sweep_start = -29
sweep_end = -vol_lim
sweep_step = -0.025
steps = int((sweep_end - sweep_start) / sweep_step)
print(steps)
# define variables we store the measurement in
data_current = []
data_voltage = []

data_current_b = []
data_voltage_b = []
# enable the output
smu.enable_output()
smu_b.enable_output()

# step through the voltages and get the values from the device
for nr in range(steps):
    
    # calculate the new voltage we want to set
    voltage_to_set = sweep_start + (sweep_step * nr)
    # set the new voltage to the SMU
    smu.set_voltage(voltage_to_set)
    smu_b.set_voltage(voltage_to_set)
    # get current and voltage from the SMU and append it to the list so we can plot it later
    [current, voltage] = smu.measure_current_and_voltage()
    [current_b, voltage_b] = smu_b.measure_current_and_voltage()
    data_voltage.append(voltage)
    data_current.append(current)
    data_current_b.append(current_b)
    data_voltage_b.append(voltage_b)
    print(str(voltage)+' V; '+str(current)+' A' + ";      " + str(voltage_b)+' V; '+str(current_b)+' A')
    
    # Write the data in a csv
    with open(filename_csv, 'a') as csvfile:
        writer = csv.writer(csvfile, delimiter=';',  lineterminator='\n')
        writer.writerow([voltage, current, voltage_b, current_b])
        
    if current_b < -cur_lim*0.99 and current < -cur_lim*0.99:
        print("breakdown")
        break
        
    
        
    

# disable the output
smu.disable_output()
smu_b.disable_output()
# properly disconnect from the device
sm.disconnect()

""" ******* Plot the Data we obtained ******** """
current_abs = np.abs(np.array(data_current))
current_b_abs = np.abs(np.array(data_current_b))
plt.plot(data_voltage, current_abs,'x-', linewidth=2, label="Channel A")
plt.plot(data_voltage_b, current_b_abs,'x-', linewidth=2, label="Channel B")
# set labels and a title
plt.xlabel('Voltage / V', fontsize=14)
plt.ylabel('|Current| / A', fontsize=14)
plt.title(experiment_title, fontsize=14)
plt.yscale("log")
plt.tick_params(labelsize = 14)
plt.tight_layout()
plt.legend()
plt.savefig(filename_pdf)


# Upload files to eLab
# (1) store name of current script, necessary for upload
filename_scr = __file__

# (2) consider all data files that were generated
elab_manager.upload_file(experiment_ID, filename_csv)
elab_manager.upload_file(experiment_ID, filename_pdf)
elab_manager.upload_file(experiment_ID, filename_scr)

# as a final step show figure
plt.show()
