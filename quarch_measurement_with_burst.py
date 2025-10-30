# Copyright (c)  Solidigm Technology Inc.  All rights reserved.
#
#
# File			:	quarch_measurement.py
# version		:	v1.0
# date			:	4/19/2023
# author		:	Rajnish Mishra @Competitive Analysis (rajnish.mishra@skhms.com, rajnish.mishra@solidigmtechnology.com)
# basis			:	Unified script to control qurach module and collect power with different metrics using QIS module 
# Major changes	: 
# 			1) @Rajnish - 4/19/2023 : First version collect data from QIS module and parse the data
#			2) @Rajnish - 7/13/2023 : replaced AvgPwr to MaxAvgPwr and MeanPwr to AvgPwr(W,5sec) 
#

from quarchpy.device import *
import sys, argparse
import subprocess as sub


import datetime
import time
import sys
import json
import os
import pandas as pd
import numpy as np

import quarchpy
from quarchpy import qisInterface
from quarchpy.device import *
from quarchpy.qis import *
from timeit import default_timer as timer

streamPath = os.path.dirname(os.path.realpath(__file__))

IP_ADDRESS = "ReST:172.28.114.108"

def to_full_name(metric):
	if metric == "idle":
		return "idle"
	metric = metric.split(',')
	result = ''
	if int(metric[2]) > 0:
			result += metric[2] + "KB "
	else:
			result += "512B "

	if metric[3] == "sequential":
			result += "Sequential "
	else:
			result += "Random "

	if metric[0] == "100":
			result += "Read "
	elif metric[0] == "0":
			result += "Write "
	else:
			result += metric[0] + "_" + metric[1] + " "

	result += "QD{}".format(metric[4])
	return result

# read json config file and storing data in global config_data
def read_config_file():
	global config_data 

	# opening and reading the JSON file
	with open("config.json", 'r') as f:
  		config_data = json.load(f)

	# Closing file
	f.close()

def main(args):
	global IP_ADDRESS
	

	
	# read config data from json file
	read_config_file()

	cmd = ' hostname '
	p = sub.Popen(cmd, shell=True, stdout=sub.PIPE, stderr=sub.PIPE)
	p_out, p_err = p.communicate()
	p_out = p_out.decode('utf-8').strip( '\n')
	#print (p_out)

	#print (IP_ADDRESS)
	if args.ip_addr != '':
		IP_ADDRESS = "ReST:"+ args.ip_addr
	else:
		IP_ADDRESS = config_data['Constant'][p_out]["QUARCH_IP_ADDR"]
		devive_id = config_data['Constant'][p_out]["QUARCH_DEVICE_ID"]
		#pass
		
	#print(devive_id)
		
	full_metric_name = to_full_name(args.metric_name)

	pwr_fp_name = ''
	pwr_fp_name_100ms = ''
	pwr_fp_name_1s = ''
	pwr_fp_name_5s = ''
	meas_sum_fp_name = ''
	if args.consist == 'Y':
		meas_sum_fp_name = config_data["OutputFiles"]["MEAS_SUM_AVG_CONSIST"]
		#pwr_fp_name = config_data["OutputFiles"]["MEASUREMENT_AVG_CONSIST"]
		pwr_fp_name_100ms = config_data["OutputFiles"]["MEASUREMENT_AVG_CONSIST_100ms"]
		pwr_fp_name_1s = config_data["OutputFiles"]["MEASUREMENT_AVG_CONSIST_1s"]
		pwr_fp_name_5s = config_data["OutputFiles"]["MEASUREMENT_AVG_CONSIST_5s"]

		#with open(pwr_fp_name, 'a') as pwr_fp: 
		#	pass 
		with open(pwr_fp_name_100ms, 'a') as pwr_fp_100ms: 
			pass 
		with open(pwr_fp_name_1s, 'a') as pwr_fp_1s: 
			pass 
		with open(pwr_fp_name_1s, 'a') as pwr_fp_5s: 
			pass 
		with open(meas_sum_fp_name, 'a') as meas_sum_fp: 
			pass 
		
		print("Consist Empty File Created Successfully")
	else:
		meas_sum_fp_name = config_data["OutputFiles"]["MEAS_SUM_AVG"]
		#pwr_fp_name = config_data["OutputFiles"]["MEASUREMENT_AVG"]
		pwr_fp_name_100ms = config_data["OutputFiles"]["MEASUREMENT_AVG_100ms"]
		pwr_fp_name_1s = config_data["OutputFiles"]["MEASUREMENT_AVG_1s"]
		pwr_fp_name_5s = config_data["OutputFiles"]["MEASUREMENT_AVG_5s"]


		#with open(pwr_fp_name, 'a') as pwr_fp: 
		#	pass 
		with open(pwr_fp_name_100ms, 'a') as pwr_fp_100ms: 
			pass 
		with open(pwr_fp_name_1s, 'a') as pwr_fp_1s: 
			pass 
		with open(pwr_fp_name_5s, 'a') as pwr_fp_5s: 
			pass 
		with open(meas_sum_fp_name, 'a') as meas_sum_fp: 
			pass 
		
		print("Empty File Created Successfully")

	drive_info_fp = open(config_data["OutputFiles"]["drive_info_file"], 'r')
	drive_info = drive_info_fp.readlines()
	cl_name = drive_info[0].split(",")[1].replace("\n","")
	ssd_capacity = drive_info[8].split(",")[1].replace("\n","")

	#if os.stat(pwr_fp_name).st_size == 0:
	#	with open(pwr_fp_name, 'a') as pwr_fp: 
			#pwr_fp.write(cl_name + ',' + ssd_capacity + '\n')
			#pwr_fp.write("Timestamp(sec)" + ',' + "Burst Max Power(W)" +  ',' + "Max Power(W)" + ',' + "Mean Power(W)"  + '\n')
	#		pass 
	
	
	#print(meas_sum_fp)
	if os.stat(meas_sum_fp_name).st_size == 0:
		print('File is empty')
		with open(meas_sum_fp_name, 'a') as meas_sum_fp: 
			meas_sum_fp.write(cl_name + ',' + ssd_capacity + '\n')
		
		for i in range(len(config_data['Constant']["HEADERS_BURST"])):
			if i != len(config_data['Constant']["HEADERS_BURST"])-1:
				with open(meas_sum_fp_name, 'a') as meas_sum_fp: 
					meas_sum_fp.write(config_data['Constant']["HEADERS_BURST"][i] + ",")
			else:
				with open(meas_sum_fp_name, 'a') as meas_sum_fp: 
					meas_sum_fp.write(config_data['Constant']["HEADERS_BURST"][i])
		with open(meas_sum_fp_name, 'a') as meas_sum_fp: 
			meas_sum_fp.write("\n")

	#with open(pwr_fp_name, 'a') as pwr_fp: 
		#pwr_fp.write(full_metric_name + '\n')
	#	pass 
	
	
	quarchpy.requiredQuarchpyVersion ("2.0.9")


	# Checks is QIS is running on the localhost
	if not isQisRunning():
		print ("-Starting QIS")
	# Start the version on QIS installed with the quarchpy, otherwise use the running version
		startLocalQis()

	myQis = qisInterface() 
	time.sleep(1)
	myQis.qis_scan_devices (scan=True)
	time.sleep(4)
	myQis.qis_scan_devices (scan=True)
	time.sleep(1)

		
	# Specify the device to connect to, we are using a local version of QIS here, otherwise specify "QIS:192.168.1.101:9722"
	print ("DEVICE name")
	print(devive_id)
	myDeviceID = devive_id
	#myDeviceID = 'tcp::QTL1995-05-001-003'
	#print (myDeviceID)
	myQuarchDevice = getQuarchDevice(myDeviceID, ConType = "QIS")
	# Convert the base device to a power device class
	myQisDevice = quarchPPM (myQuarchDevice)

	# Prints out connected module information        
	print ("MODULE CONNECTED: \n" + myQisDevice.sendCommand ("*idn?"))

	print ("-Waiting for drive to be ready")
	# Setup the voltage mode and enable the outputs. This is used so the script is compatible with older XLC modules which do not autodetect the fixtures
	myQisDevice.setupPowerOutput()
	# Wait for device to power up and become ready 
	time.sleep(3)

	print ("-Setting up module record parameters")

	# Sets for a manual record trigger, so we can start the stream from the script
	msg = myQisDevice.sendCommand("record:trigger:mode manual")
	if (msg != "OK"):
		print ("Failed to set trigger mode: " + msg)
	# Set the averaging rate to the module to 0 (4uS) as the closest to base, 16 (64uS)
	#msg = myQisDevice.sendCommand ("record:averaging 4")   
	msg = myQisDevice.sendCommand ("record:averaging 16")   
	if (msg != "OK"):
		print ("Failed to set hardware averaging: " + msg)
	# Set the resampling mode to give us exactly 100uS
	msg = myQisDevice.sendCommand ("stream mode resample 100uS")
	if (msg != "OK"):
		print ("Failed to set software resampling: " + msg)
	# Ask QIS to include power calculations
	msg = myQisDevice.sendCommand ("stream mode power enable")
	if (msg != "OK"):
		print ("Failed to set power record mode: " + msg)
	# Ask QIS to include power total
	msg = myQisDevice.sendCommand ("stream mode power total enable")
	if (msg != "OK"):
		print ("Failed to set total power record mode: " + msg)
	# Ensure the latest level of header is requested so PPM and PAM data format is the same in the CSV
	msg = myQisDevice.sendCommand ("stream mode header v3")
	if (msg != "OK"):
		print ("Failed to set software resampling: " + msg)


	print ("-Recording data...")
	# Start a stream, using the local folder of the script and a time-stamp file name in this example
	#fileName = "RawData100us.csv"        
	fileName = full_metric_name+ "100us.csv"        
	fileName = fileName.replace(" ", "")

	print(fileName)
	myQisDevice.startStream (streamPath + fileName, 2000, 'Example stream to file with 2000Mb limit',separator=",")
			
	# Wait for a desired seconds to record data then stop the stream     
	print ((args.metric_time)-(config_data['Constant']["RUNTIMETP_EARLY_FINISH"]))
	for x in range((args.metric_time)-(config_data['Constant']["RUNTIMETP_EARLY_FINISH"])):
		time.sleep(1)
		print (".")

	print ("-Stopping recording")
	start = timer()
	myQisDevice.stopStream()    
	end = timer()
	print(str((end - start)) + " Seconds to save the stream")

#	print ("-Closing module")
#	myQisDevice.closeConnection()

	

	# Request raw CSV data from the stream, into the local folder (NOTE: current QPS does not support spaces in the export path)
	rawOutputPath = streamPath + fileName
	
	print ("raw file is = " + rawOutputPath)

	temp_df_sum = pd.DataFrame()

	def split_dataframe(df, chunk_size):
		list_of_chunks = [df[i:i+chunk_size] for i in range(0, df.shape[0], chunk_size)]
		return list_of_chunks

	#df = pd.read_csv("1idle60sec-qisRawData100us.csv")
	print ((args.metric_time)-(config_data['Constant']["RUNTIMETP_EARLY_FINISH"]))
	nrow= ((args.metric_time)-(config_data['Constant']["RUNTIMETP_EARLY_FINISH"]))*10000	
	print(nrow)
	df = pd.read_csv(rawOutputPath, nrows=nrow)
	#print(df)
	

	burst_sample = list((df["12V uW"]))
	time_sample = list((df["Time uS"]))
	total_sample = len(df.index)


	cl_list = []
	ssd_list = []
	metric_list = []
	cl_list.append(cl_name)
	ssd_list.append(ssd_capacity )
	metric_list.append(full_metric_name )
	df_cl = pd.DataFrame(cl_list,columns=['ClName'])
	df_ssd = pd.DataFrame(ssd_list,columns=['SsdCap'])
	df_metric = pd.DataFrame(metric_list,columns=['MetricName'])
	df_cpy = 0
	if args.metric_name == 'idle':
		#print("RAJNIHHHSH")
		#print(result_5s)

		#print(result_100ms.describe())
		df_cpy = df
		thrh_mctp = 1.2*df['12V uW'].mean()
		print(thrh_mctp)
		print(df['12V uW'].std())

		if df['12V uW'].std() > 0.1:
			
			print("MCTP DETECTED")
			#print(thrh_mctp)
			print(df.describe())
			df = df[df['12V uW'] < thrh_mctp ]
			print(df.describe())
	print("RRRRRRR")

	chunk_size = 1000
	temp_list_mean=[]
	temp_list_max=[]
	temp_list_rms=[]
	
	list_of_chunks = split_dataframe(df, chunk_size)
	print("rajnish\n")
	
	for i, chunk in enumerate(list_of_chunks):
		if chunk_size == (len(chunk.index)):
			temp_list_mean.append(chunk["12V uW"].mean())
			temp_list_max.append(chunk["12V uW"].max())
			temp_list_rms.append(np.sqrt((chunk["12V uW"] ** 2).mean()))
			
	print(temp_list_rms)
	print("ABABABABABBA")
	df1_avg_100ms = pd.DataFrame(temp_list_mean,columns=['AvgPwr(W)'])
	df1_max_100ms = pd.DataFrame(temp_list_max,columns=['MaxBurstPwr(W)'])
	df1_rms_100ms = pd.DataFrame(temp_list_rms,columns=['RMSPwr(W)'])
		
	time_df = pd.DataFrame({'Timestamp(ms)':range(1, (len(df1_avg_100ms.index))+1)})
	result_100ms = pd.concat([time_df,df1_max_100ms,df1_avg_100ms,df1_rms_100ms,df_cl,df_ssd,df_metric], axis=1)
	#result_100ms = pd.concat([time_df,df1_max_100ms,df1_avg_100ms,df_cl,df_ssd,df_metric], axis=1)
	result_100ms['Timestamp(ms)'] = result_100ms['Timestamp(ms)'] * 100
	result_100ms['AvgPwr(W)'] = result_100ms['AvgPwr(W)'].div(1000000).round(2)
	result_100ms['MaxBurstPwr(W)'] = result_100ms['MaxBurstPwr(W)'].div(1000000).round(2)
	result_100ms['RMSPwr(W)'] = result_100ms['RMSPwr(W)'].div(1000000).round(2)
	print(result_100ms.describe())
	

	print("Rajnish 100ms data")
	print(result_100ms)
	#print(result_100ms['AvgPwr(W)'].mean())
	#print(result_100ms['AvgPwr(W)'].max())
	#print(result_100ms['MaxBurstPwr(W)'].max())

	if args.metric_name == 'idle':
		print("in Idle")
		chunk_size = 1000
		temp_list_mean=[]
		temp_list_max=[]
		temp_list_rms=[]
		
		list_of_chunks = split_dataframe(df_cpy, chunk_size)
		print("rajnish\n")
		
		for i, chunk in enumerate(list_of_chunks):
			
			if chunk_size == (len(chunk.index)):
		
				temp_list_mean.append(chunk["12V uW"].mean())
				temp_list_max.append(chunk["12V uW"].max())
				temp_list_rms.append(np.sqrt((chunk["12V uW"] ** 2).mean()))
				
		#print(temp_list)
		df1_avg_100ms = pd.DataFrame(temp_list_mean,columns=['AvgPwr(W)'])
		df1_max_100ms = pd.DataFrame(temp_list_max,columns=['MaxBurstPwr(W)'])
		df1_rms_100ms = pd.DataFrame(temp_list_max,columns=['RMSPwr(W)'])
			
		time_df = pd.DataFrame({'Timestamp(ms)':range(1, (len(df1_avg_100ms.index))+1)})
		result_100ms_tmp = pd.concat([time_df,df1_max_100ms,df1_avg_100ms,df1_rms_100ms,df_cl,df_ssd,df_metric], axis=1)
		#result_100ms_tmp = pd.concat([time_df,df1_max_100ms,df1_avg_100ms,df_cl,df_ssd,df_metric], axis=1)
		result_100ms_tmp['Timestamp(ms)'] = result_100ms_tmp['Timestamp(ms)'] * 100
		result_100ms_tmp['AvgPwr(W)'] = result_100ms_tmp['AvgPwr(W)'].div(1000000).round(2)
		result_100ms_tmp['MaxBurstPwr(W)'] = result_100ms_tmp['MaxBurstPwr(W)'].div(1000000).round(2)
		result_100ms_tmp['RMSPwr(W)'] = result_100ms_tmp['RMSPwr(W)'].div(1000000).round(2)
		
		print(result_100ms_tmp)
		result_100ms_tmp.to_csv(pwr_fp_name_100ms, mode='a', index=False, lineterminator='\n')
	else:
		print(result_100ms)
		result_100ms.to_csv(pwr_fp_name_100ms, mode='a', index=False, lineterminator='\n')

	print("Rajnish 1s data")
	chunk_size = 10
	temp_list_mean=[]
	temp_list_max=[]
	temp_list_rms=[]
	
	list_of_chunks = split_dataframe(result_100ms, chunk_size)
	#print("rajnish\n")
	
	for i, chunk in enumerate(list_of_chunks):
		
		if chunk_size == (len(chunk.index)):
	
			temp_list_mean.append(chunk["AvgPwr(W)"].mean())
			temp_list_max.append(chunk["MaxBurstPwr(W)"].max())
			temp_list_rms.append(np.sqrt((chunk["RMSPwr(W)"] ** 2).mean()))
			
	#print(temp_list)
	df1_avg_1s = pd.DataFrame(temp_list_mean,columns=['AvgPwr(W)'])
	df1_max_1s = pd.DataFrame(temp_list_max,columns=['MaxBurstPwr(W)'])
	df1_rms_1s = pd.DataFrame(temp_list_rms,columns=['RMSPwr(W)'])
		
	time_df = pd.DataFrame({'Timestamp(1s)':range(1, (len(df1_avg_1s.index))+1)})
	result_1s = pd.concat([time_df,df1_max_1s,df1_avg_1s,df1_rms_1s,df_cl,df_ssd,df_metric], axis=1)
	#result_1s = pd.concat([time_df,df1_max_1s,df1_avg_1s,df_cl,df_ssd,df_metric], axis=1)
	result_1s['Timestamp(1s)'] = result_1s['Timestamp(1s)'] * 1
	#print(result_1s)
	#print(result_1s.describe())
	#print(result_1s['AvgPwr(W)'])
	#print(result_1s['MaxBurstPwr(W)'])
	result_1s['AvgPwr(W)'] = result_1s['AvgPwr(W)'].round(2)
	result_1s['RMSPwr(W)'] = result_1s['RMSPwr(W)'].round(2)
	#result_1s['AvgPwr(W)'] = result_1s['AvgPwr(W)'].div(1000000).round(2)
	#result_1s['MaxBurstPwr(W)'] = result_1s['MaxBurstPwr(W)'].div(1000000).round(2)

	#print("Rajnish 1s data")
	#print(result_100ms['AvgPwr(W)'].mean())
	#print(result_100ms['AvgPwr(W)'].max())
	#print(result_100ms['MaxBurstPwr(W)'].max())
	result_1s.to_csv(pwr_fp_name_1s, mode='a', index=False, lineterminator='\n')
	

	print("Rajnish 5s data")
	chunk_size = 5
	temp_list_mean=[]
	temp_list_max=[]
	temp_list_rms=[]
	
	list_of_chunks = split_dataframe(result_1s, chunk_size)
	#print("rajnish\n")
	
	for i, chunk in enumerate(list_of_chunks):
		
		if chunk_size == (len(chunk.index)):
	
			temp_list_mean.append(chunk["AvgPwr(W)"].mean())
			temp_list_max.append(chunk["MaxBurstPwr(W)"].max())
			temp_list_rms.append(np.sqrt((chunk["RMSPwr(W)"] ** 2).mean()))
			
	#print(temp_list)
	df1_avg_5s = pd.DataFrame(temp_list_mean,columns=['AvgPwr(W)'])
	df1_max_5s = pd.DataFrame(temp_list_max,columns=['MaxBurstPwr(W)'])
	df1_rms_5s = pd.DataFrame(temp_list_rms,columns=['RMSPwr(W)'])
		
	time_df = pd.DataFrame({'Timestamp(5s)':range(1, (len(df1_avg_5s.index))+1)})
	result_5s = pd.concat([time_df,df1_max_5s,df1_avg_5s,df1_rms_5s,df_cl,df_ssd,df_metric], axis=1)
	#result_5s = pd.concat([time_df,df1_max_5s,df1_avg_5s,df_cl,df_ssd,df_metric], axis=1)
	result_5s['Timestamp(5s)'] = result_5s['Timestamp(5s)'] * 5
	#print(result_5s)
	#print(result_5s.describe())
	#print(result_5s['AvgPwr(W)'])
	#print(result_5s['MaxBurstPwr(W)'])

	result_5s['AvgPwr(W)'] = result_5s['AvgPwr(W)'].round(2)
	result_5s['RMSPwr(W)'] = result_5s['RMSPwr(W)'].round(2)
	#result_5s['AvgPwr(W)'] = result_5s['AvgPwr(W)'].div(1000000).round(2)
	#result_5s['MaxBurstPwr(W)'] = result_5s['MaxBurstPwr(W)'].div(1000000).round(2)

	#print("Rajnish 5s data")
	#print(result_100ms['AvgPwr(W)'].mean())
	#print(result_100ms['AvgPwr(W)'].max())
	#print(result_100ms['MaxBurstPwr(W)'].max())
	result_5s.to_csv(pwr_fp_name_5s, mode='a', index=False, lineterminator='\n')

	###################
	
	with open(meas_sum_fp_name, 'a') as meas_sum_fp: 
			#meas_sum_fp.write(full_metric_name+ "," + "," + str(result_100ms['MaxBurstPwr(W)'].max()) + "," + str(result_100ms['AvgPwr(W)'].max()) + "," + str(result_100ms['AvgPwr(W)'].mean().round(2)) + "," + "," + str(total_sample) + '\n')
			meas_sum_fp.write(full_metric_name+ "," + "," + str(result_5s['MaxBurstPwr(W)'].max()) + "," + str(result_5s['AvgPwr(W)'].max()) + "," + str(result_5s['AvgPwr(W)'].mean().round(2)) + "," + "," + str(total_sample) + '\n')

	cmd = ' rm -rf ' + rawOutputPath
	print (cmd)
	p = sub.Popen(cmd, shell=True, stdout=sub.PIPE, stderr=sub.PIPE)
	p_out, p_err = p.communicate()

if __name__ == "__main__":
	st = time.time()
	parser = argparse.ArgumentParser(description=__doc__)
	parser.add_argument('--metric_name', type=str, default='', required=True, help='Metric name passing to quarch_measurement script')
	parser.add_argument('--metric_time', type=int, default='', required=True, help='This is the runtime for each FIO metric from performance_workload.py script')
	parser.add_argument('--ip_addr', type=str, default='', required=False, help='This is the ip address of quarch port connected to drive, will be used in quarch_measurement.py script')
	parser.add_argument('--consist', type=str, default='N', required=False, help='This is to collect power during cosistency ')
	main(parser.parse_args())
	elapsed_time = time.time() - st
	print('Execution time:', time.strftime("%H:%M:%S", time.gmtime(elapsed_time)))
