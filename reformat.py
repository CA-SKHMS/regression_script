import sys
import subprocess as sub
import re
from collections import OrderedDict
import os

PWR_FILE = "daily_pwr_consist_temp_1s.csv"
FORMAT_PWR = "daily_pwr_consist_1s_formatted.csv"

def exec_cmd(command, log=False, name="", log_top=False):
	p = sub.Popen(command, shell=True, stdout=sub.PIPE, stderr=sub.PIPE)
	if log_top:
		top_log(p,name)
	p_out, p_err = p.communicate()
	
	if log:
		print (p_out)
		print (',')

	return [p_out, p_err]

def find_entry_end_index(start,data):
	for c,line in enumerate(data[start+1:]):
		line = line.strip()
		if len(line.split()) != 1:
			return start + 1 + c
					

def convert_metric_name(name):
	result = ''
	name = name.split()
	if "KB" in name[0]:
		size = name[0].replace("KB","")
	else:
		size = 0
	r_w = name[1].lower()
	access_type = name[2].lower()
	QD = name[3].replace("QD","")

	if access_type == "write":
		result += "0,100,%s" % size
	elif access_type == "read":
		result += "100,0,%s" % size
	else:
		access_type = access_type.split('_')
		result += "%s,%s,%s" % (access_type[0], access_type[1],size)

	if r_w.startswith("seq"):
		result += ',sequential,%s,1' % QD
	else:
		result += ',random,%s' % QD
		if int(QD) < 8:
			result += ',1'
		else:
			result += ',8'

	return result  


def read_pwr_data(pwr_summary):
	result = dict()
	with open(pwr_summary,"r+") as in_f:
		pwr_data = in_f.readlines()
		#idle
		idle = pwr_data[2].strip().split(',')
		result["idle"] = idle[2:-1]

		for line in pwr_data[3:]:
			line = line.strip().split(',')
			metric_name = convert_metric_name(line[0])
			result[metric_name] = line[2:-1]
			
	return result

def init_pwr_consistency():
	global pwr_consistency_dict
	metrics = ["sr","sw","mix","rr","rw"]
	pwr_consistency_dict = OrderedDict()
	for item in metrics:
		pwr_consistency_dict[item] = []

def calculate_consis_helper(burst_data, max_data):

	burst_avg = sum(burst_data) / len(burst_data)
	burst_consis = (burst_avg / max(burst_data)) * 100
	
	max_avg = sum(max_data) / len(max_data)
	max_consis = (max_avg / max(max_data)) * 100
	

	return [burst_consis,max_consis]

def shorten_wl(metric):
	metric = metric.lower().split()
	result = ''
	if "sequential" in metric:
		if "write" in metric:
			result = "sw"
		else:
			result = "sr"
	else:
		if "write" in metric:
			result = "rw"
		elif "read" in metric:
			result = "rr"
		else:
			result = "mix"
	return result

def calculate_consistency():
	with open(PWR_FILE,"r+") as f:
		data = f.readlines()
		burst_pwr = [] 
		max_pwr =  []
		format_data = []

		format_dict = OrderedDict()
		FIRST = True
		wl_count = 0
		for c,line in enumerate(data):
			line = line.strip().split(',')
			if "MetricName" in line:
				if FIRST:
					format_data.append(','.join(line))
					metric_key = data[c+1].strip().split(',')[-1]
					wl_key = shorten_wl(metric_key)
				if not FIRST:
					consis = calculate_consis_helper(burst_pwr, max_pwr)
					pwr_consistency_dict[wl_key] = consis
					format_dict[wl_count] = format_data
	
					wl_count +=1
					format_data = [','.join(line)]
					burst_pwr = [] 
					max_pwr = []
					metric_key = data[c+1].strip().split(',')[-1]
					wl_key = shorten_wl(metric_key)
				FIRST = False
			else:
				format_data.append(','.join(line))
				burst_pwr.append(float(line[1]))
				max_pwr.append(float(line[2]))
			
		format_dict[wl_count] = format_data
		consis = calculate_consis_helper(burst_pwr,max_pwr)
		pwr_consistency_dict[wl_key] = consis
		
		data_size = sys.maxsize
		for i in format_dict.keys():
			if len(format_dict[i]) < data_size:
				data_size = len(format_dict[i])
		
		with open(FORMAT_PWR,"w") as f:
			for i in range(data_size):
				line = []
				for j in format_dict.keys():
					line.append(format_dict[j][i])
				out = ','.join(line)
				f.write(out +'\n')
			
				

	

def main():

	filenames = [pos_file for pos_file in os.listdir('./') if "daily_pwr_summary.csv" in pos_file]

	pwr_data = read_pwr_data(filenames[0])
	filenames = [pos_file for pos_file in os.listdir('./') if "tp.csv" in pos_file and "top" not in pos_file and "logpage" not in pos_file and "daily" not in pos_file and "old" not in pos_file]

	#PWR_HEADERS = ["MaxBurstPwr(W)", "MaxPwr(W)", "MeanPwr(W)"]
	PWR_HEADERS = ["Burst Max Power(W)", "Max Power(W)", "Mean Power(W)","Throughput/W"]
	to_copy = []
	old_tp = filenames[0].replace("tp.csv","tp.csv_old")
	
	with open(filenames[0],"r+") as in_f:
		tp_lines = in_f.readlines()
		with open(old_tp,"w+") as old_f:
			for lines in tp_lines:
				old_f.write(lines)
		headers = tp_lines[0].strip().split(',')
		#headers[6] = "KIOPS"
		#headers[7] = "MB/s"
		for item in PWR_HEADERS:
			headers.append(item)
		
		tp_lines[0] = ','.join(headers)
		to_copy.append(','.join(headers))
		for line in tp_lines[1:-5]:
			line = line.strip()
			line_temp = line.split(',')
			metric_name = ','.join(line_temp[:6])
			if metric_name in pwr_data.keys():
				for pwr in pwr_data[metric_name]:
					line_temp.append(pwr)

			line = ','.join(line_temp)
			to_copy.append(line)
		init_pwr_consistency()
		calculate_consistency()

		consis_lines = tp_lines[-5:]
		
		for line in consis_lines:
			line = line.strip().split(',')
			line[-1] = "{:.4f}".format(float(line[-1]))
			metric = line[0]
			line = ','.join(line)
			line += ",,{:.4f},{:.4f},,".format(pwr_consistency_dict[metric][0],pwr_consistency_dict[metric][1])
			to_copy.append(line)
		
		
		idle = "0,0,0,0,0,0,0,0,"
		for pwr in pwr_data["idle"]:
			idle += pwr + ','
		to_copy.append(idle)
		in_f.seek(0,0)

		for i in to_copy:
			in_f.write(i + '\n') 

main()
