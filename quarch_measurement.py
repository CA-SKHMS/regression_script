# Copyright (c)  Solidigm Technology Inc.  All rights reserved.
#
#
# File			:	quarch_measurement.py
# version		:	v0.2
# date			:	10/26/2022
# author		:	Rajnish Mishra @Competitive Analysis (rajnish.mishra@skhms.com, rajnish.mishra@solidigmtechnology.com)
# basis			:	Unified script to control qurach module and collect power with different metrics 
# Major changes	: 
#		   	1) @Anthony - 12/15/2022 : Removed metric name dictionary and added function to dynamically build dict instead
# 			2) @Rajnish - 10/26/2022 : First version [ To utilize RECORDING commands "REC" by new 
#					Quarch FW to improve pwr accuracy.
#               			Each time stamp data will produce average of 16K@4us samples (65.5ms). ]
#

from quarchpy.device import *
import sys, argparse
import subprocess as sub

import datetime
import time
import sys
import json
import os

#MEASUREMENT = 'daily_pwr.csv'
#MEASUREMENT_MAX = 'daily_pwr_max.csv'
#MEAS_SUM = 'daily_pwr_summary.csv'
#MEAS_SUM_MAX = 'daily_pwr_max_summary.csv'
#drive_info_file = 'drive_info.csv'
#COMMAND_LOGS = 'command_output_pwr.csv'

headers = ["Metric Name","Throughput","Max Power(W)","Mean Power(W)","#samples"]

#RUNTIMETP_EARLY_FINISH = 20

IP_ADDRESS = "ReST:172.28.114.108"
max_pwr = (0.0)
mean_pwr = (0.0)
sum_pwr = (0.0)
counter = (0)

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
	
	full_metric_name = to_full_name(args.metric_name)

	#print (IP_ADDRESS)
	#--------------------------Open Connection using ReST--------------------------------------------------
	myDevice1 = quarchDevice(IP_ADDRESS)
	#------------------------------------------------------------------------------------------------------

	if args.consist == 'Y':
		pwr_fp = open(config_data["OutputFiles"]["MEASUREMENT_AVG_CONSIST"], 'a+')
		meas_sum_fp = open(config_data["OutputFiles"]["MEAS_SUM_AVG_CONSIST"], 'a+')
	else:
		pwr_fp = open(config_data["OutputFiles"]["MEASUREMENT_AVG"], 'a+')
		meas_sum_fp = open(config_data["OutputFiles"]["MEAS_SUM_AVG"], 'a+')

	#pwr_fp = open(config_data["OutputFiles"]["MEASUREMENT_AVG"], 'a+')
	drive_info_fp = open(config_data["OutputFiles"]["drive_info_file"], 'r')
	drive_info = drive_info_fp.readlines()
	cl_name = drive_info[0].split(",")[1].replace("\n","")
	ssd_capacity = drive_info[8].split(",")[1].replace("\n","")

	if pwr_fp.readline() == "":
		pwr_fp.write(cl_name + ',' + ssd_capacity + '\n')
	
	
	dlogs_fp = open(config_data["OutputFiles"]["COMMAND_LOGS"], 'a+')
	#meas_sum_fp = open(config_data["OutputFiles"]["MEAS_SUM_AVG"], 'a+')
	if meas_sum_fp.readline() == "":
		meas_sum_fp.write(cl_name + ',' + ssd_capacity + '\n')
		'''
		for i in range(len(headers)):
			if i != len(headers)-1:
				meas_sum_fp.write(headers[i] + ",")
			else:
				meas_sum_fp.write(headers[i])
		'''
		for i in range(len(config_data['Constant']["HEADERS"])):
			if i != len(config_data['Constant']["HEADERS"])-1:
				meas_sum_fp.write(config_data['Constant']["HEADERS"][i] + ",")
			else:
				meas_sum_fp.write(config_data['Constant']["HEADERS"][i])
		meas_sum_fp.write("\n")

	#time.sleep(1)
	"""
	if args.metric_name in daily_metric_names.keys():
		pwr_fp.write(daily_metric_names[args.metric_name]+ '\n')
	"""
	pwr_fp.write(full_metric_name + '\n')
	
	#--------------------------Quarch Stream and Rec commands----------------------------------------------
	dlogs_fp.write(myDevice1.sendCommand("CONF:STREAM:ENABLE ON"))
	dlogs_fp.write(myDevice1.sendCommand("REC:12V:VOLT:ENA ON"))
	dlogs_fp.write(myDevice1.sendCommand("REC:3V3:VOLT:ENA OFF"))
	dlogs_fp.write(myDevice1.sendCommand("REC:3V3:CUR:ENA OFF"))
	dlogs_fp.write(myDevice1.sendCommand("REC:5V:VOLT:ENA OFF"))
	dlogs_fp.write(myDevice1.sendCommand("REC:5V:CUR:ENA OFF"))
	#-----------------Rec Run -> Rec stop -> collect data from Quarch RAM to a buffer -----------------------
	dlogs_fp.write(myDevice1.sendCommand("REC:AVE 16K"))
	buffer_list1 = ""
	dlogs_fp.write(myDevice1.sendCommand("REC RUN"))
	#print (args.metric_time)
	#print (config_data['Constant']["RUNTIMETP_EARLY_FINISH"])
	#print ((args.metric_time)-(config_data['Constant']["RUNTIMETP_EARLY_FINISH"]))
	time.sleep((args.metric_time)-(config_data['Constant']["RUNTIMETP_EARLY_FINISH"]))
	dlogs_fp.write(myDevice1.sendCommand("REC STOP"))
	buffer_list = myDevice1.sendCommand("REC:DUMP ALL")
	buffer_list1 = buffer_list1 + buffer_list





	dlogs_fp.write(myDevice1.sendCommand("CONF:STREAM:ENABLE OFF"))
	data = buffer_list1.split("\n")
	#--------------------Logic to calculate power-------------------------------------------------------------


	for i in range(1,(len(data)-1)):
		line = data[i].split(",")
		calculated_val = (float(line[1])* float(line[2]))/1000000 #Ex: 12000mV * 436.921mA = 5,243,052mW => 5.2430W
		global counter
		global sum_pwr
		global max_pwr
		global mean_pwr
		counter += 1
		sum_pwr = sum_pwr + calculated_val
		if(max_pwr<calculated_val):
			max_pwr = calculated_val
		line[1] = str(round(calculated_val,4))
		line = line[0:2] # Time (us),xxx mV,xxx mA => Retain only Time (us) & xxx W
		line = ','.join(line)
		pwr_fp.write(line)
		pwr_fp.write("\n")


	mean_pwr = sum_pwr/float(len(data)-1)
	mean_pwr = round(mean_pwr, 4)
	max_pwr = round(max_pwr, 4)
	
	meas_sum_fp.write(full_metric_name+ "," + "," + str(max_pwr) + "," + str(mean_pwr) + "," + str(counter) + '\n')


if __name__ == "__main__":
	parser = argparse.ArgumentParser(description=__doc__)
	parser.add_argument('--metric_name', type=str, default='', required=True, help='Metric name passing to quarch_measurement script')
	parser.add_argument('--metric_time', type=int, default='', required=True, help='This is the runtime for each FIO metric from performance_workload.py script')
	parser.add_argument('--ip_addr', type=str, default='', required=False, help='This is the ip address of quarch port connected to drive, will be used in quarch_measurement.py script')
	parser.add_argument('--consist', type=str, default='N', required=False, help='This is to collect power during cosistency ')
	main(parser.parse_args())
