# Copyright (c)  Solidigm Technology Inc.  All rights reserved.
#
#
# File			:	full_perf_qos_regr.py
# version		:	v1.1
# date			:	12/07/2022
# author		:	Sean Shin @Competitive Analysis (seongwon.shin@skhms.com, sean.shin@solidigmtechnology.com)
# basis			:	Unified script to contain multiple scripts with user options 
# Major changes	: 
#		   	1) @Sean - 09/21/2021 : Skeleton design
#			2) @Rajnish - 10/16/2022 : First version of unified script which cover throughput, QOS and power script together.
#			3) @Rajnish - 10/19/22 : updated qos_workload function for correct metric config value.
#			4) @Rajnish - 11/1/22 : added support to collect power during consistency
#			5) @Anthony - 11/21/2022 : fixed RW preconditioning + removed sleep time in non-consistency workloads for pwr
#			6) @Anthony - 12/15/2022 : Weekly now enabled, after bug fixes + performance governer scaling included now
#			7) @Rajnish - 12/15/2022 : Added burst, max and mean power support for 64uS data sample
#
#

import sys
import time
import subprocess as sub
import argparse
import datetime
import time
import csv  
import json  
import os
import re
from collections import OrderedDict


# read json config file and storing data in global config_data
def read_config_file():
	global config_data 

	# opening and reading the JSON file
	with open("config.json", 'r') as f:
  		config_data = json.load(f)

	# Closing file
	f.close()


# call quarch_measurement.py file to collect power data
def quarch_get_power(metric_name, metric_time, ip='',consist='N'):
	#print (metric_name + " " + str(metric_time))
	sub.Popen(['gnome-terminal', '-e',"bash -c 'export DISPLAY=:0.0; $SHELL'"])
	#sub.Popen(['gnome-terminal', '-e',"bash -c 'sudo python quarch_measurement.py --metric_name=%s --metric_time=%d --ip_addr=%s --consist=%s; $SHELL'" % (metric_name,metric_time, ip,consist)])
	if config_data['Constant']['BURST_PWR']=='Y':
		#sub.Popen(['gnome-terminal', '-e',"bash -c 'sudo python3.10 quarch_measurement_with_burst.py --metric_name=%s --metric_time=%d --ip_addr=%s --consist=%s; $SHELL'" % (metric_name,metric_time, ip,consist)])
		sub.Popen('sudo python3.10 quarch_measurement_with_burst.py --metric_name=%s --metric_time=%d --ip_addr=%s --consist=%s >> quarch_qis_output.txt' % (metric_name,metric_time, ip,consist), shell=True, stdin=sub.PIPE, stdout=sub.PIPE, close_fds=True)
	else:
		#sub.Popen(['gnome-terminal', '-e',"bash -c 'sudo python quarch_measurement.py --metric_name=%s --metric_time=%d --ip_addr=%s --consist=%s; $SHELL'" % (metric_name,metric_time, ip,consist)])
		sub.Popen('sudo python quarch_measurement.py --metric_name=%s --metric_time=%d --ip_addr=%s --consist=%s >> quarch_qis_output.txt' % (metric_name,metric_time, ip,consist), shell=True, stdin=sub.PIPE, stdout=sub.PIPE, close_fds=True)


# execute commands 
def exec_cmd(command, log=False, name="", log_top=False, log_time=False):
	#print (str(log)+" "+command)
	if log_time:
		start = get_sys_time()
	p = sub.Popen(command, shell=True, stdout=sub.PIPE, stderr=sub.PIPE, universal_newlines=True)
    #p = sub.Popen(command, shell=True, stdout=sub.PIPE, stderr=sub.PIPE)

	if log_top:
		top_log(p,name,command)
	p_out, p_err = p.communicate()

	if log_time:
		end = get_sys_time()
	
	if log != False:
		log.write(p_out)
		log.write(',')
	
	if log_time:
		return [p_out, p_err, start, end]
	return [p_out, p_err]

def top_log(process,name,cmd):
	data = []
	if config_data['Constant']['ON_TP_WL']:
		fileName = config_data['OutputFiles']['TOP_TP_LOG']
	else:
		fileName = config_data['OutputFiles']['TOP_QOS_LOG']

	with open(fileName, "a") as topFile:
		cmd_temp = cmd.split()

		for item in cmd_temp:
			if "runtime" in item:
				runtime = int(item.split('=')[1])

		num_iterations = runtime // config_data['Constant']['TOP_SLEEP_TIME']
		count = 0

		top_cmd = config_data['HostCLI']['CMD_TOP']
		topFile.write('"{}"'.format(name) + '\n')
		poll = process.poll()

		while poll is None:
			p_out, p_err = exec_cmd(top_cmd)
			entries = p_out.split('\n')
			for e in entries:
				if e != '':
					data.append(strip_top_entry(e.split()))
			poll = process.poll()
			if count < (num_iterations - 2):
				count +=1
				time.sleep(config_data['Constant']['TOP_SLEEP_TIME'])
		
		data.sort(key = lambda data: data[0])
		for entry in data:
			topFile.write(','.join(entry) + '\n')

		topFile.write("AVERAGES:\n")
		write_cpu_average(data,topFile)

		topFile.write('\n\n')

def strip_top_entry(entry):
	for i in range(len(entry)):
		entry[i] = entry[i].strip()
	return entry

def write_cpu_average(data,topFile):
	averages_dict = OrderedDict()
	for entry in data:
		if entry[0] not in averages_dict.keys():
			averages_dict[entry[0]] = [entry[config_data['Constant']['TOP_CPU_INDEX']]]
		else:
			averages_dict[entry[0]].append(entry[config_data['Constant']['TOP_CPU_INDEX']])
				
	for process in averages_dict.keys():
		cpu_avg = 0
		for cpu in averages_dict[process]:
			cpu_avg = cpu_avg + float(cpu)
		cpu_avg = cpu_avg / len(averages_dict[process])
		averages_dict[process] = cpu_avg
		if process == data[0][0]:
			topFile.write("PID {} (PARENT),{:.2f}%".format(process,cpu_avg) + '\n')
		else:
			topFile.write("PID {},{:.2f}%".format(process,cpu_avg) + '\n')

	total_avg = 0
	if len(averages_dict.keys()) == 1:
		total_avg = averages_dict[data[0][0]]
	else:
		temp = []
		for process in averages_dict.keys():
			temp.append(averages_dict[process])
		for i in range(1,len(temp)):
			total_avg += temp[i]

	topFile.write("TOTAL,{:.2f}".format(total_avg) + '\n')

def set_gen_config():
        cmd = "hostname"
        p_out, p_err = exec_cmd(cmd)
        model = p_out.strip().split('-')[1]
        found = False

        #match gen lists with model
        for i in range(5,2,-1):
                gen = "GEN{}_SERVERS".format(i)
                for server_type in config_data["Constant"][gen]:
                        if re.search(server_type, model):
                                config_data["Constant"]["GEN"] = i
                                break


def getLinkSpeed(device):
	set_gen_config()
	m = re.match(r".*nvme(\d+)n(\d+)", device)
	p_out, p_err = exec_cmd("readlink -f /sys/class/nvme/nvme" + str(m.groups()[0]))

	#print(p_out) /sys/devices/pci0000:00/0000:00:01.1/0000:01:00.0/nvme/nvme0
	num_chars = 7
	pattern = rf'(.{{{num_chars}}})/nvme/'
	matches = re.findall (pattern,p_out.strip())
	
	p_out, p_err = exec_cmd(config_data["HostCLI"]["CMD_PCI"] + ' -s ' + matches[0])
	
	LINK_GOOD = GEN_GOOD = WIDTH_GOOD = ATTR_GOOD = False
	bads = []
	link_status = ''

	pci_list = p_out.strip().split('\n')
	for c,line in enumerate(pci_list):
		line = line.strip()
		if "LnkSta" in line and "LnkSta2" not in line:
			link_status = line + pci_list[c+1]
			break

	gen = "GEN_{}_SPEED".format(config_data["Constant"]["GEN"])
	width = config_data["HostCLI"]["NUM_LINKS"]
	attributes = config_data["HostCLI"]["LINK_ATTRIB"]

	if re.search(config_data["HostCLI"][gen],link_status):
		GEN_GOOD = True
	if re.search(width,link_status):
		WIDTH_GOOD = True
	if re.search(attributes,link_status):
		ATTR_GOOD = True
	
	if GEN_GOOD and WIDTH_GOOD and ATTR_GOOD:
		LINK_GOOD = True
	else:
		if not GEN_GOOD:
			bads.append("Gen")
		if not WIDTH_GOOD:
			bads.append("Width")
		if not ATTR_GOOD:
			bads.append("Attributes")
	return [LINK_GOOD,bads]



# collect log pages and store in log file
def getLogpages(device, fp, lat_tracker, ftl_stat, name, start, end=''):
	try:
		exec_cmd("sudo drive-manager settings set printmode csv")
		if config_data['Constant']['FIRST_LOGPAGE']:
			createLogpageCSV(device,fp,start)
			config_data['Constant']['FIRST_LOGPAGE'] = False
		else:
			getLogpageCSV(device,fp,name,start,end)
			
		exec_cmd("sudo drive-manager settings set printmode text")
		"""
		with open(lat_tracker, 'a') as f:
			f.write("------------ %s -------------\n" % (name))
		exec_cmd("python nvme_skh_lat-stats.py %s --write --read >> %s" % (device, lat_tracker), False)

		with open(ftl_stat, 'a') as f:
			f.write("------------ %s -------------\n" % (name))
		for i in range(config_data['Constant']["NUM_OF_NAND"]):
			exec_cmd("sudo drive-manager vu shell nand%d ftl_stat %s\n >> %s" % (i, device, ftl_stat), False)
		"""
	except Exception as e: 
		print("Error in getLogpages:\n")
		print(e)


# collect log pages as per log id
def getLog(logid, device):
	cmd = 'sudo ' + config_data['Constant']["DM_ADDRESS"]
	p = sub.Popen(cmd, shell=True, stdout=sub.PIPE, stderr=sub.PIPE, universal_newlines=True)
	p_out, p_err = p.communicate()
	p_out = p_out.decode('utf-8')
	infos = p_out.split('\n')
	driveId = -1
	for info in infos:
		if info.find(device)!=-1:
			driveId = info.split(' ')[0]
			break;
	if driveId == -1:
		raise RuntimeError('Drive not found in drive manager') 
	cmd += ' logpage ' + str(logid) + ' ' + str(driveId)
	p = sub.Popen(cmd, shell=True, stdout=sub.PIPE, stderr=sub.PIPE, universal_newlines=True)
	p_out, p_err = p.communicate()
	p_out = p_out.decode('utf-8')
	return p_out


def getLogIDLine(data,logID):
        pattern = "Logpage id: {}".format(logID)
        for i in range(len(data)):
                if pattern in data[i]:
                        return i
        return -1

def isHex(s):
        try:
                int(s,16)
                return True
        except ValueError:
                return False

def isKey(line):
        if line.isdigit() or isHex(line):
                return False
        return True

def remove_lines(data):
        WAFER_INFO_ID = [56,128]
        #NAND_TEMP_ID = [186,1]
        NAND_TEMP_ID = [57,1]
        #WAFER_INFO2_ID = [407,4]
        WAFER_INFO2_ID = [276,4]
        DRAM_WAFER_ID = [198,4]

        data = data[:WAFER_INFO_ID[0]] + data[WAFER_INFO_ID[0] + WAFER_INFO_ID[1] + 1:]
        data = data[:NAND_TEMP_ID[0]] + data[NAND_TEMP_ID[0] + NAND_TEMP_ID[1] + 1:]
        data = data[:WAFER_INFO2_ID[0]] + data[WAFER_INFO2_ID[0] + WAFER_INFO2_ID[1] + 1:]
        data = data[:DRAM_WAFER_ID[0]] + data[DRAM_WAFER_ID[0] + DRAM_WAFER_ID[1] + 1:]

        return data


def createLogpage_helper(fp,data):
	for i in range(1,len(data)):
		line = data[i]
		if line != '':
			line = line.split(',')
			for k in range(len(line)):
				if line[k] != '':
					if isKey(line[k]):
						next_line = line[k+1]
						if not isKey(next_line):
								entry = line[k] + ',' + next_line
						else:
								entry = line[k]
						fp.write(entry + '\n')


#create logpage.csv
def createLogpageCSV(device,fp,start):
	with open(fp,"w") as out_file:
		workload = "Before Test"

		link_text = "PCIe Link"
		link_stat = getLinkSpeed(device)
		if link_stat[0]:
			link_text += ',Good'
		else:
			link_text += ',Warning: {} not desired'.format(link_stat[1])
		
		out_file.write("Workload," + "{}".format(workload) + "\n")
		out_file.write(link_text + "\n")
		#add "date" for host timestamp
		out_file.write("Start Time" + ',%s\n' % start)
		out_file.write("End Time" + ',\n')
		out_file.write("Calculated WAF" + ',\n\n')

		for id in config_data['Constant']['LOG_ID_ADDR']:
			log_cmd = "sudo drive-manager logpage {}".format(id) + ' ' + config_data['CmdLineArguments']['DEVICE']
			p_out, p_err = exec_cmd(log_cmd)
			log_lines = p_out.split('\n')
			if int(id) == 254:
				log_lines = remove_lines(log_lines)
			out_file.write("Logpage id: {}\n".format(id))
			createLogpage_helper(out_file, log_lines)
			out_file.write("\n\n")

		
		config_data['Constant']['WL_COUNT'] += 1

def getLogpageCSV_helper(data, logid):
	cmd = "sudo drive-manager logpage {}".format(logid) + ' ' + config_data['CmdLineArguments']['DEVICE']
	p_out, p_err = exec_cmd(cmd)
	
	line_tracker = getLogIDLine(data,logid) + 1
	log_lines = p_out.split('\n')
	if int(logid) == 254:
		log_lines = remove_lines(log_lines)

	for i in range(1,len(log_lines)):
		line = log_lines[i]
		if line != '':
			line = line.split(',')
			for k in range(len(line)):
				if line[k] != '':
					if isKey(line[k]):
						next_line = line[k+1]
						if not isKey(next_line):
								data[line_tracker] = data[line_tracker].strip() + ',' + next_line
						else:
								data[line_tracker] = data[line_tracker].strip()

						line_tracker+=1
	return data

def getLogpageCSV(device, fp, name, start, end):
	with open(fp,"r+") as log_file:
		log_file_lines = log_file.readlines()

		workload = to_full_name(name)
		log_file_lines[0] = log_file_lines[0].strip() + ',' + "{}".format(workload)
		
		pcie_link = ','
		link_stat = getLinkSpeed(device) 
		if link_stat[0]:
			pcie_link += 'Good'
		else:
			pcie_link += 'Warning: {} not desired'.format(link_stat[1])
		
		get_waf_counters(device, True)
		"""
		if WAF_tracker['rawNAND_delta'] != 0 or WAF_tracker['hostWrites_delta'] != 0:
			WAF = float(WAF_tracker['rawNAND_delta'] / WAF_tracker['hostWrites_delta'])
		else:
			WAF = 0
		"""
		
		global WAF_tracker
		if WAF_tracker['rawNAND_delta'] == 0 or WAF_tracker['hostWrites_delta'] == 0:
			WAF = 0
		else:
			WAF = float(WAF_tracker['rawNAND_delta'] / WAF_tracker['hostWrites_delta'])
		
		log_file_lines[1] = log_file_lines[1].strip()  + pcie_link
		log_file_lines[2] = log_file_lines[2].strip() + ',%s' % start
		log_file_lines[3] = log_file_lines[3].strip() + ',%s' % end 
		log_file_lines[4] = log_file_lines[4].strip() + ",{:.2f}".format(WAF)



		for id in config_data['Constant']['LOG_ID_ADDR']:
			log_file_lines = getLogpageCSV_helper(log_file_lines,id)
		
		log_file.seek(0)
		for l in log_file_lines:
			log_file.write(l.strip() + '\n')
		log_file.truncate()
		config_data['Constant']['WL_COUNT'] += 1



# collect drive information 
def driveInfo(device):
	cmd = 'sudo ' + config_data['Constant']["DM_ADDRESS"]
	p = sub.Popen(cmd, shell=True, stdout=sub.PIPE, stderr=sub.PIPE, universal_newlines=True)
	p_out, p_err = p.communicate()
	p_out = p_out.decode('utf-8')

	infos = p_out.split('\n')
	driveId = -1
	for info in infos:
		if info.find(device)!=-1:
			driveId = info.split(' ')[0]
			break;
	if driveId == -1:
		raise RuntimeError('Drive not found in drive manager') 
	cmd += ' info ' + str(driveId)
	p = sub.Popen(cmd, shell=True, stdout=sub.PIPE, stderr=sub.PIPE, universal_newlines=True)
	p_out, p_err = p.communicate()
	p_out = p_out.decode('utf-8')
	return p_out

# update the context, this function is related to update date for DTF
def update_context_addr():
	dirpaths = os.getcwd().split('/')
	if config_data["TestServerEnvironment"]["RESULT_DIR"] not in dirpaths:
		print(config_data["TestServerEnvironment"]["RESULT_DIR"], "is not in dir path!")
		return

	driveindex = dirpaths.index(config_data["TestServerEnvironment"]["RESULT_DIR"]) + 1
	return dirpaths[driveindex]

#convert FIO formatted name to full metric name i.e 100,0,128,seq,128,1 => 128KB SeqWrite QD128
def to_full_name(metric):
	metric = metric.split(',')
	if len(metric) < 2:
		return ''.join(metric)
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

# collect Power State detail
def getPS(device):
	cmd =  'nvme id-ctrl %s | grep "ps "' % (device)
	p_out, p_err = exec_cmd(cmd , False)
	psCnt = 0
	for line in p_out.split('\n'):
		if 'non-operational enlat' in line:
			break
		elif 'operational enlat' in line:
			psCnt += 1
	return psCnt

def cpu_pin(tc):
	"""
	result = None
	cpu_path = 'sudo cat /sys/class/nvme/nvme%s/device/local_cpulist'
	for d in config_data['Constant']['NVME_DEV']:
		x = re.search(d,device)
		if x:
			p = sub.Popen(cpu_path % (d[4]), shell=True, stdout=sub.PIPE, stderr=sub.PIPE)
			p_out, p_err = p.communicate()
			result = p_out.strip()
	"""
	result = " --cpus_allowed_policy=split --cpus_allowed=%s"
	if tc == 1:
		return result % '0'

	return result % '0-{}'.format(tc-1)


# execute trim cmd and collect power during idle state 
def trim(device, size, pwr_option, THROUGHPUT_RUN_TIME):
	
	if size < 1024*1024*1024:
		cmd = "sudo fio --filename=%s --iodepth=1 --offset=0 --bs=%s --size=%s --loop=1 --rw=trim --name=unmapall" \
			" --ioengine=libaio --eta=never" % (device, size, size)
	else:
		cmd = "sudo fio --filename=%s --iodepth=1 --offset=0 --bs=1G --size=%s --loop=1 --rw=trim --name=unmapall " \
			"--ioengine=libaio --eta=never" % (device, size)
	p_out, p_err = exec_cmd(cmd, False)
	print ("trim done")

	'''
	if p_err != '':
		raise RuntimeError('fio: got error with rc:%d, error:%s' % (rc, p_err))
	else:
		time.sleep(config_data['Constant']["TRIM_SLEEP_TIME"])
		if pwr_option == "Y":
			quarch_get_power('idle',THROUGHPUT_RUN_TIME) #To measure idle power of SSD after Trim
		time.sleep(THROUGHPUT_RUN_TIME)
	'''	

def change_PS(device,ps):
	cmd = 'sudo nvme set-feature %s -f 2 %s -v %s' % (device, device, ps)
	exec_cmd(cmd)
	time.sleep(5)

# get current power state of device
def get_currentPS(device):
	cmd = 'sudo nvme get-feature %s -f 2 -H' % (device)
	p_out, p_err = exec_cmd(cmd)
	
	for line in p_out.split('\n'):
		if line.strip().startswith('Power'):
				ps = line.strip().split()[-1]
	return ps

# collect idle pwr by switching to Non-Op PS (if 'NON_OPERATIONAL' = true)
def collect_idle_pwr(device, runtime):
	currentPS = get_currentPS(device)
	idle_ps = currentPS

	if config_data['Constant']['NON_OPERATIONAL']:
		cmd =  'sudo nvme id-ctrl %s | grep "ps "' % (device)
		p_out, p_err = exec_cmd(cmd)
		
		for line in p_out.split('\n'):
			if 'non-operational enlat' in line:
				idle_ps = line.strip().split()[1]
		
	cmd = 'sudo nvme set-feature %s -f 2 %s -v %s' % (device, device, idle_ps)
	exec_cmd(cmd)

	time.sleep(runtime)		
	quarch_get_power('idle', runtime)	
	time.sleep(runtime + 30)

	cmd = 'sudo nvme set-feature %s -f 2 %s -v %s' % (device, device, currentPS)
	exec_cmd(cmd)

def get_sys_time(before=False):
	cmd = 'date +"%H:%M:%S"'
	if before:
		cmd = 'date +"%a %b %d %H:%M:%S %Z %Y"'
	p = sub.Popen(cmd, shell=True, stdout=sub.PIPE, stderr=sub.PIPE, universal_newlines=True)
	p_out, p_err = p.communicate()
	
	return p_out.strip()

def get_waf_counters(device, after=False):
	global WAF_tracker
	try:
		cmd = "nvme get-log -i 0xc0 -l 512 {} > 0xc0_logpage_temp.log".format(device)
		exec_cmd(cmd)
		cmd = "python smart_log_decoder.py 0xc0_logpage_temp.log"
		
		rawNAND = exec_cmd(cmd)[0]
		rawNAND = int(rawNAND.strip().split('\n')[0].split('\t')[-1].strip())
		exec_cmd("rm 0xc0_logpage_temp.log")
	except ValueError: #counters @ 0 will throw error in smart_log_decoder.py
		rawNAND = 0 	

	cmd = "nvme smart-log {} | grep data_units_written".format(device)
	host_writes = exec_cmd(cmd)[0].strip().split(':')
	host_writes = int(host_writes[-1].strip().replace(',',''))
	
	if after == False:
		WAF_tracker['rawNAND_before'] = int(rawNAND)
		WAF_tracker['hostWrites_before'] = int(host_writes)
		#print("beforeeeee")
		#print(WAF_tracker)
	else:
		NAND_delta= rawNAND - WAF_tracker['rawNAND_before']
		host_delta = host_writes - WAF_tracker['hostWrites_before']
		host_delta = host_delta * (512 * 1000)
		WAF_tracker['rawNAND_delta'] = NAND_delta
		WAF_tracker['hostWrites_delta'] = host_delta
		#print("afterrrrr")
		#print(WAF_tracker)





# execute qos workload as per config file
def qos_workload(device, runtype_option, pwr_option, trace_option):

    
	if runtype_option == "Daily":
		rndBs = config_data["DailyQosMetrics"]["rndBs"]
		rndQD = config_data["DailyQosMetrics"]["rndQD"]
		rrRatio = config_data["DailyQosMetrics"]["rrRatio"]
		WARMUP_TIME = config_data["DailyQosMetrics"]["WARMUP_TIME"]
		RUN_TIME = config_data["DailyQosMetrics"]["RUN_TIME"]
		
	else:
		rndBs = config_data["WeeklyQosMetrics"]["rndBs"]
		rndQD = config_data["WeeklyQosMetrics"]["rndQD"]
		rrRatio = config_data["WeeklyQosMetrics"]["rrRatio"]
		WARMUP_TIME = config_data["WeeklyQosMetrics"]["WARMUP_TIME"]
		RUN_TIME = config_data["WeeklyQosMetrics"]["RUN_TIME"]
	

	config_data['Constant']['FIRST_LOGPAGE'] = True
	fp = config_data["OutputFiles"]["QOS_LOG_PAGE_CSV"]
	start_time = get_sys_time(True)
	getLogpages(device, fp, config_data["OutputFiles"]["LAT_TRACKER_QOS_LOG"], config_data["OutputFiles"]["FTL_STAT_QOS_LOG"], config_data["MetricName"]["BEFORE_TEST"],start_time)


	config_data['Constant']['ON_TP_WL'] = False
	p_out, p_err = exec_cmd("lsblk -b -drno SIZE %s" % device, False)
	size = (int(p_out.strip()) >> 12) << 12	
	
	filename = config_data["OutputFiles"]["QOS_JSON"]

	sys.stdout = open(filename, 'w')

	#change to throughput profile 
	cmd = config_data['HostCLI']['QOS_PROFILE']
	exec_cmd(cmd)

	rnd_cmd = config_data["Constant"]["CMN_CMD"]  + " --time_based --runtime=%d --random_generator=tausworthe64 " + " --direct=1 --output-format=json " + " --norandommap --randrepeat=0 "	+ " --ramp_time=%d " % WARMUP_TIME
	
	qos_file = open(filename,"w")
	qos_file.write('[\n')

	# Random Read
	for bs in rndBs:
		for qd in rndQD:
			tc = 1
			qdVal = qd
			if qd == 32:
				qdVal = 16
				tc = 2
			""""
			if qd >= config_data['Constant']["CORES"]:
				tc = config_data['Constant']["CORES"]
				qdVal = qdVal / config_data['Constant']["CORES"]
			"""
			name = "100,0,%d,random,%d,%d" % (bs, qd, tc)
			#		--filename --numjobs --iodepth --bs --size --io_size --rw --runtime --name
			get_waf_counters(device)
			exec_out = exec_cmd((rnd_cmd+"--write_lat_log=%s --log_avg_msec=1000 --log_max_value=1 ") 
				% (device, tc, qdVal, bs*1024, size, size, 'randread',  name, RUN_TIME, name)+ cpu_pin(tc), qos_file, name, True, True)
			getLogpages(device, fp, config_data["OutputFiles"]["LAT_TRACKER_QOS_LOG"], config_data["OutputFiles"]["FTL_STAT_QOS_LOG"], name, exec_out[-2], exec_out[-1])
		
	
	# Random Write
	for bs in rndBs:
		for qd in rndQD:
			tc = 1
			qdVal = qd
			if qd == 32:
				qdVal = 16
				tc = 2
			""""
			if qd >= config_data['Constant']["CORES"]:
				tc = config_data['Constant']["CORES"]
				qdVal = qdVal / config_data['Constant']["CORES"]
			"""
			name = "0,100,%d,random,%d,%d" % (bs, qd, tc)

			#exec_fio(rnd_cmd % (device, tc, qdVal, bs*1024, size, size, 'randwrite', warmupTime, name), False)
			#exec_fio((rnd_cmd+"--write_lat_log=%s --log_avg_msec=1000 --log_max_value=1 ") 
			#	% (device, tc, qdVal, bs*1024, size, size, 'randwrite', runtimeQoS, name, name), True, name, True)
			#getLogpages(device, fp, "latency_tracker_qos.log", "ftl_stat_qos.log", name)

			get_waf_counters(device)
			exec_out = exec_cmd((rnd_cmd+"--write_lat_log=%s --log_avg_msec=1000 --log_max_value=1 ") 
				% (device, tc, qdVal, bs*1024, size, size, 'randwrite',  name, RUN_TIME, name) + cpu_pin(tc), qos_file, name, True, True)
			getLogpages(device, fp, config_data["OutputFiles"]["LAT_TRACKER_QOS_LOG"], config_data["OutputFiles"]["FTL_STAT_QOS_LOG"], name, exec_out[-2], exec_out[-1])
		

	# Random Mixed Read Ratio 
	for rr in rrRatio:
		for qd in rndQD:
			tc = 1
			qdVal = qd
			if qd == 32:
				qdVal = 16
				tc = 2
			"""
			if qd >= config_data['Constant']["CORES"]:
				tc = config_data['Constant']["CORES"]
				qdVal = qdVal / config_data['Constant']["CORES"]
			"""
		
			name = "%d,%d,%d,random,%d,%d" % (rr, 100-rr, config_data['Constant']["RND_SUSTAINED_BS"], qd, tc)
			
			get_waf_counters(device)
			exec_out = exec_cmd((rnd_cmd + "--rwmixread=%d --unified_rw_reporting=0 --write_lat_log=%s --log_avg_msec=1000 --log_max_value=1 ") 
				% (device, tc, qdVal, config_data['Constant']["RND_SUSTAINED_BS"]*1024, size, size, 'randrw',  name, RUN_TIME, rr, name) + cpu_pin(tc), qos_file, name, True, True)
			getLogpages(device, fp, config_data["OutputFiles"]["LAT_TRACKER_QOS_LOG"], config_data["OutputFiles"]["FTL_STAT_QOS_LOG"], name, exec_out[-2], exec_out[-1])
	
	qos_file.write('{}]')
	qos_file.close()


# execute performance workload as per config file
def throughput_workload(device, runtype_option, pwr_option, trace_option):

	if runtype_option == "Daily":
		seqBs = config_data["DailyMetrics"]["seqBs"]
		seqQD = config_data["DailyMetrics"]["seqQD"]
		rndBs = config_data["DailyMetrics"]["rndBs"]
		rndQD = config_data["DailyMetrics"]["rndQD"]
		rrRatio = config_data["DailyMetrics"]["rrRatio"]
		WARMUP_TIME = config_data["DailyMetrics"]["WARMUP_TIME"]
		THROUGHPUT_RUN_TIME = config_data["DailyMetrics"]["RUN_TIME"]
		CONSIST_TIME = config_data["DailyMetrics"]["CONSIST_TIME"]
	else:
		seqBs = config_data["WeeklyMetrics"]["seqBs"]
		seqQD = config_data["WeeklyMetrics"]["seqQD"]
		rndBs = config_data["WeeklyMetrics"]["rndBs"]
		rndQD = config_data["WeeklyMetrics"]["rndQD"]
		rrRatio = config_data["WeeklyMetrics"]["rrRatio"]
		WARMUP_TIME = config_data["WeeklyMetrics"]["WARMUP_TIME"]
		THROUGHPUT_RUN_TIME = config_data["WeeklyMetrics"]["RUN_TIME"]
		CONSIST_TIME = config_data["WeeklyMetrics"]["CONSIST_TIME"]

	config_data['Constant']['FIRST_LOGPAGE'] = True
	
	p_out, p_err = exec_cmd("lsblk -b -drno SIZE %s" % device, False)
	size = (int(p_out.strip()) >> 12) << 12	

	fp = config_data["OutputFiles"]["TP_LOG_PAGE_CSV"]
	start_time = get_sys_time(True)
	getLogpages(device, fp, config_data["OutputFiles"]["LAT_TRACKER_TP_LOG"], config_data["OutputFiles"]["FTL_STAT_TP_LOG"], config_data["MetricName"]["BEFORE_TEST"],start_time)

	#change to throughput profile 
	cmd = config_data['HostCLI']['THROUGHPUT_PROFILE']
	exec_cmd(cmd)

	
	cmd = "sudo chrt -f 1 fio --filename={} --numjobs=8 --iodepth=64 --offset=0M --bs=4K --size=100% --io_size=100% --rw=randread --buffered=0 --time_based --runtime=60 --name=test --group_reporting --random_generator=tausworthe64 --disable_lat=1 --disable_slat=1 --disable_bw_measurement=1 --direct=1 --ioengine=libaio  --percentile=99:99.9:99.99:99.999:99.9999:99.99999:99.999999:99.9999999  --norandommap --randrepeat=0 --invalidate=1 --end_fsync=0 --cpus_allowed=0-7 --cpus_allowed_policy=split --ramp_time=60 > unmapped_randread_fio.log".format(device)
	exec_cmd(cmd)

	if pwr_option == "Y":
		collect_idle_pwr(config_data["CmdLineArguments"]["DEV_NVME"], THROUGHPUT_RUN_TIME)
	
	trim(device, size, pwr_option, THROUGHPUT_RUN_TIME)

	time.sleep(config_data['Constant']['TRIM_SLEEP_TIME'])


	filename = config_data["OutputFiles"]["TP_JSON"]
	logPageFilename = config_data["OutputFiles"]["TP_LOG_PAGE_LOG"]

	#sys.stdout = open(filename, 'w')
	
	
	seq_cmd = config_data["Constant"]["CMN_CMD"] + " --thread --time_based --runtime=%d" + " --output-format=json " + " --ramp_time=%d " % WARMUP_TIME
	rnd_cmd = config_data["Constant"]["CMN_CMD"]  + " --time_based --runtime=%d --random_generator=tausworthe64 " + " --direct=1 --output-format=json " + " --norandommap --randrepeat=0 " + " --ramp_time=%d " % WARMUP_TIME
	seq_pre_cond_cmd = config_data["Constant"]["SEQ_PRE_COND_CMD"]
	rnd_pre_cond_cmd = config_data['Constant']["RND_PRE_COND_CMD"]

	hostname, p_err = exec_cmd("hostname")

	tp_file = open(filename,"w")
	tp_file.write('[\n')

	# Precondition: Seq 128K write - 1x drive capacity	
	if config_data['Constant']["NEED_SEQ_PRE_COND"] == "Y":
		currentPS = get_currentPS(config_data["CmdLineArguments"]["DEV_NVME"])
		change_PS(config_data["CmdLineArguments"]["DEV_NVME"],0)
		get_waf_counters(device)
		exec_out = exec_cmd(seq_pre_cond_cmd % (device, config_data['Constant']["SEQ_PRE_CND_QD"], config_data['Constant']["SEQ_PRE_CND_BS"], size, size) + cpu_pin(1), log_time=True)
		getLogpages(device, fp, config_data["OutputFiles"]["LAT_TRACKER_TP_LOG"], config_data["OutputFiles"]["FTL_STAT_TP_LOG"], config_data["MetricName"]["SEQ_WR_PRE"], exec_out[-2], exec_out[-1])
		change_PS(config_data["CmdLineArguments"]["DEV_NVME"],currentPS)


	if config_data['Constant']["NEED_SEQ_CONSIST"] == "Y":
		# Seq write consistency
		for bs in config_data['Constant']["SEQ_CONSIST_BS"]:
			for qd in config_data['Constant']["SEQ_CONSIST_QD"]:
				name = "0,100,%d,sequential,%d,%d" % (bs, qd, 1)
				if pwr_option == "Y":
					time.sleep(config_data['Constant']["IDLE_BETWEEN_OPERATION"])
					#quarch_get_power(name,CONSIST_TIME,'','Y') #To measure power during sw consistency
					quarch_get_power(name,THROUGHPUT_RUN_TIME,'','Y')
				get_waf_counters(device)
				exec_out = exec_cmd((seq_cmd+" --write_iops_log=%s --log_avg_msec=1000 ") % (device, 1, qd, bs*1024, size, size, 'write', name, CONSIST_TIME, 'sw') + cpu_pin(1), tp_file, "SW QD128 Consistency", True, True)
				getLogpages(device, fp, config_data["OutputFiles"]["LAT_TRACKER_TP_LOG"], config_data["OutputFiles"]["FTL_STAT_TP_LOG"], config_data["MetricName"]["SEQ_WR_CONSIST"], exec_out[-2], exec_out[-1])

		
		# Seq read consistency
		for bs in config_data['Constant']["SEQ_CONSIST_BS"]:
			for qd in config_data['Constant']["SEQ_CONSIST_QD"]:
				name = "100,0,%d,sequential,%d,%d" % (bs, qd, 1)
				if pwr_option == "Y":
					time.sleep(config_data['Constant']["IDLE_BETWEEN_OPERATION"])
					#quarch_get_power(name,CONSIST_TIME,'','Y') #To measure power during sr consistency
					quarch_get_power(name,THROUGHPUT_RUN_TIME,'','Y')
				get_waf_counters(device)
				exec_out = exec_cmd((seq_cmd+" --write_iops_log=%s --log_avg_msec=1000 ") % (device, 1, qd, bs*1024, size, size, 'read', name, CONSIST_TIME, 'sr') + cpu_pin(1), tp_file, "SR QD128 Consistency", True, True)
				getLogpages(device, fp, config_data["OutputFiles"]["LAT_TRACKER_TP_LOG"], config_data["OutputFiles"]["FTL_STAT_TP_LOG"], config_data["MetricName"]["SEQ_RD_CONSIST"], exec_out[-2], exec_out[-1])


	# Empty seqBs to skip seq operation
	if len(seqBs) > 0:
		# Sequential Read
		for bs in seqBs:
			for qd in seqQD:
				if bs == 128 and qd == 128:
					continue
				name = "100,0,%d,sequential,%d,%d" % (bs, qd, 1)
				
				if pwr_option == "Y":
					#time.sleep(config_data['Constant']["IDLE_BETWEEN_OPERATION"])
					quarch_get_power(name,THROUGHPUT_RUN_TIME, '', 'N') #To measure power during SR
				get_waf_counters(device)
				exec_out = exec_cmd(seq_cmd % (device, 1, qd, bs*1024, size, size, 'read', name, THROUGHPUT_RUN_TIME) + cpu_pin(1), tp_file, name, True, True)
				getLogpages(device, fp, config_data["OutputFiles"]["LAT_TRACKER_TP_LOG"], config_data["OutputFiles"]["FTL_STAT_TP_LOG"], name, exec_out[-2], exec_out[-1])

		# Sequential Write
		for bs in seqBs:
			for qd in seqQD:
				if bs == 128 and qd == 128:
					continue
				name = "0,100,%d,sequential,%d,%d" % (bs, qd, 1)
				
				if pwr_option == "Y":
					#time.sleep(config_data['Constant']["IDLE_BETWEEN_OPERATION"])
					quarch_get_power(name,THROUGHPUT_RUN_TIME, '', 'N') #To measure power during SW
				get_waf_counters(device)
				exec_out = exec_cmd(seq_cmd % (device, 1, qd, bs*1024, size, size, 'write', name, THROUGHPUT_RUN_TIME) + cpu_pin(1), tp_file, name, True, True)
				getLogpages(device, fp, config_data["OutputFiles"]["LAT_TRACKER_TP_LOG"], config_data["OutputFiles"]["FTL_STAT_TP_LOG"], name, exec_out[-2], exec_out[-1])


	# Precondition: Rnd 4k (16k for certain drives) write - 1x drive capacity
	if config_data['Constant']["NEED_RND_PRE_COND"] == "Y":
		currentPS = get_currentPS(config_data["CmdLineArguments"]["DEV_NVME"])
		change_PS(config_data["CmdLineArguments"]["DEV_NVME"],0)
		get_waf_counters(device)
		exec_out = exec_cmd(rnd_pre_cond_cmd % (device, config_data['Constant']["RND_PRE_CND_QD"], config_data['Constant']["RND_PRE_CND_BS"], size, size) + cpu_pin(1), log_time=True)
		getLogpages(device, fp, config_data["OutputFiles"]["LAT_TRACKER_TP_LOG"], config_data["OutputFiles"]["FTL_STAT_TP_LOG"], config_data["MetricName"]["RND_WR_PRE"],exec_out[-2], exec_out[-1])
		change_PS(config_data["CmdLineArguments"]["DEV_NVME"],currentPS)

	if config_data['Constant']["NEED_RND_CONSIST"] == "Y":
		# Random read/write/mix consistency
		for bs in config_data['Constant']["RND_CONSIST_BS"]:
			for qd in config_data['Constant']["RND_CONSIST_QD"]:
				tc = 1
				qdVal = qd
				if qd >= config_data['Constant']["CORES"]:
					tc = config_data['Constant']["CORES"]
					qdVal = qdVal / config_data['Constant']["CORES"]
				name = "0,100,%d,random,%d,%d" % (bs, qd, tc)
				if pwr_option == "Y":
					time.sleep(config_data['Constant']["IDLE_BETWEEN_OPERATION"])
					#quarch_get_power(name,CONSIST_TIME,'','Y') #To measure power during randwrite consistency
					quarch_get_power(name,THROUGHPUT_RUN_TIME,'','Y')

				get_waf_counters(device)
				exec_out = exec_cmd((rnd_cmd+"--write_iops_log=%s --log_avg_msec=1000 ") % (device, tc, qdVal, bs*1024, size, size, 'randwrite', name, CONSIST_TIME,  'rw') + cpu_pin(tc), tp_file, "RW QD512 Consistency",True, True)
				getLogpages(device, fp, config_data["OutputFiles"]["LAT_TRACKER_TP_LOG"], config_data["OutputFiles"]["FTL_STAT_TP_LOG"], config_data["MetricName"]["RND_WR_CONSIST"], exec_out[-2], exec_out[-1])
				

				name = "100,0,%d,random,%d,%d" % (bs, qd, tc)
				if pwr_option == "Y":
					time.sleep(config_data['Constant']["IDLE_BETWEEN_OPERATION"])
					#quarch_get_power(name,CONSIST_TIME,'','Y') #To measure power during randread consistency
					quarch_get_power(name,THROUGHPUT_RUN_TIME,'','Y')

				get_waf_counters(device)
				exec_out = exec_cmd((rnd_cmd+"--write_iops_log=%s --log_avg_msec=1000 ") % (device, tc, qdVal, bs*1024, size, size, 'randread', name, CONSIST_TIME, 'rr') + cpu_pin(tc), tp_file, "RR QD512 Consistency", True, True)
				getLogpages(device, fp, config_data["OutputFiles"]["LAT_TRACKER_TP_LOG"], config_data["OutputFiles"]["FTL_STAT_TP_LOG"], config_data["MetricName"]["RND_RD_CONSIST"], exec_out[-2], exec_out[-1])
				

				name = "%d,%d,%d,random,%d,%d" % (70, 30, config_data['Constant']["RND_SUSTAINED_BS"], qd, tc)
				if pwr_option == "Y":
					time.sleep(config_data['Constant']["IDLE_BETWEEN_OPERATION"])
				
					#quarch_get_power(name,CONSIST_TIME,'','Y') #To measure power during randmix consistency
					quarch_get_power(name,THROUGHPUT_RUN_TIME,'','Y')
				get_waf_counters(device)
				exec_out = exec_cmd((rnd_cmd + "--rwmixread=%d --unified_rw_reporting=0 --write_iops_log=%s --log_avg_msec=1000 ") % (device, tc, qdVal, config_data['Constant']["RND_SUSTAINED_BS"]*1024, size, size, 'randrw', name, CONSIST_TIME, config_data['Constant']['RND_CONSIST_RW_RATIO'], 'mix') + cpu_pin(tc), tp_file, "MixRW QD512 Consistency", True, True)
				getLogpages(device, fp, config_data["OutputFiles"]["LAT_TRACKER_TP_LOG"], config_data["OutputFiles"]["FTL_STAT_TP_LOG"], config_data["MetricName"]["RND_MIX_CONSIST"], exec_out[-2], exec_out[-1])
				


	# Random Mixed Read Ratio 
	if len(rrRatio) > 0:
		if runtype_option == "Daily":
			for rr in rrRatio:
				for bs in rndBs:
					for qd in rndQD:
						if bs == 4 and qd == 512 and rr == 70:
							continue
						tc = 1
						qdVal = qd
						if qd >= config_data['Constant']["CORES"]:
							if qd == 1024:
								tc = 16
								qdVal = qdVal / 16
							else:
								tc = config_data['Constant']["CORES"]
								qdVal = qdVal / config_data['Constant']["CORES"]
						name = "%d,%d,%d,random,%d,%d" % (rr, 100-rr, bs, qd, tc)
						
						if pwr_option == "Y":
							#time.sleep(config_data['Constant']["IDLE_BETWEEN_OPERATION"])
							quarch_get_power(name,THROUGHPUT_RUN_TIME, '', 'N') #To measure power during MixedWorkload
						get_waf_counters(device)
						exec_out = exec_cmd((rnd_cmd + "--rwmixread=%d --unified_rw_reporting=0 ") 
							% (device, tc, qdVal, bs*1024, size, size, 'randrw', name, THROUGHPUT_RUN_TIME, rr) + cpu_pin(tc), tp_file, name, True, True)
						getLogpages(device, fp, config_data["OutputFiles"]["LAT_TRACKER_TP_LOG"], config_data["OutputFiles"]["FTL_STAT_TP_LOG"], name, exec_out[-2], exec_out[-1])
						
		#weekly - only collect 4KB BS
		else:
			for rr in rrRatio:
				for qd in rndQD:
					if rr == 70 and qd == 512:
						continue
					tc = 1
					qdVal = qd
					if qd >= config_data['Constant']["CORES"]:
						tc = config_data['Constant']["CORES"]
						qdVal = qdVal / config_data['Constant']["CORES"]
					name = "%d,%d,%d,random,%d,%d" % (rr, 100-rr, bs, qd, tc)
					
					if pwr_option == "Y":
						#time.sleep(config_data['Constant']["IDLE_BETWEEN_OPERATION"])
						quarch_get_power(name,THROUGHPUT_RUN_TIME, '', 'N') #To measure power during MixedWorkload

					get_waf_counters(device)
					exec_out = exec_cmd((rnd_cmd + "--rwmixread=%d --unified_rw_reporting=0 ") 
						% (device, tc, qdVal, config_data['Constant']["RND_SUSTAINED_BS"]*1024, size, size, 'randrw', name, THROUGHPUT_RUN_TIME, rr) + cpu_pin(tc), tp_file, name, True, True)
					getLogpages(device, fp, config_data["OutputFiles"]["LAT_TRACKER_TP_LOG"], config_data["OutputFiles"]["FTL_STAT_TP_LOG"], name, exec_out[-2], exec_out[-1])
					

	# Random Read
	if len(rndBs) > 0:
		for bs in rndBs:
			for qd in rndQD:
				if bs == 4 and qd == 512:
					continue
				tc = 1
				qdVal = qd
				if qd >= config_data['Constant']["CORES"]:
					if qd == 1024:
						tc = 16
						qdVal = qdVal / 16
					else:
						tc = config_data['Constant']["CORES"]
						qdVal = qdVal / config_data['Constant']["CORES"]
				name = "100,0,%d,random,%d,%d" % (bs, qd, tc)

				if pwr_option == "Y":
					#time.sleep(config_data['Constant']["IDLE_BETWEEN_OPERATION"])
					quarch_get_power(name,THROUGHPUT_RUN_TIME, '', 'N') #To measure power during RR
				get_waf_counters(device)
				exec_out = exec_cmd(rnd_cmd % (device, tc, qdVal, bs*1024, size, size, 'randread', name, THROUGHPUT_RUN_TIME) + cpu_pin(tc), tp_file, name, True, True)
				getLogpages(device, fp, config_data["OutputFiles"]["LAT_TRACKER_TP_LOG"], config_data["OutputFiles"]["FTL_STAT_TP_LOG"], name, exec_out[-2], exec_out[-1])
				
		
		# Random Write
		for bs in rndBs:
			for qd in rndQD:
				if bs == 4 and qd == 512:
					continue
				tc = 1
				qdVal = qd
				if qd >= config_data['Constant']["CORES"]:
					if qd == 1024:
						tc = 16
						qdVal = qdVal / 16
					else:
						tc = config_data['Constant']["CORES"]
						qdVal = qdVal / config_data['Constant']["CORES"]
				name = "0,100,%d,random,%d,%d" % (bs, qd, tc)
				
				if pwr_option == "Y":
					#time.sleep(config_data['Constant']["IDLE_BETWEEN_OPERATION"])
					quarch_get_power(name,THROUGHPUT_RUN_TIME, '', 'N') #To measure power during SW
				get_waf_counters(device)
				exec_out = exec_cmd(rnd_cmd % (device, tc, qdVal, bs*1024, size, size, 'randwrite', name, THROUGHPUT_RUN_TIME) + cpu_pin(tc), tp_file, name, True, True)
				getLogpages(device, fp, config_data["OutputFiles"]["LAT_TRACKER_TP_LOG"], config_data["OutputFiles"]["FTL_STAT_TP_LOG"], name, exec_out[-2], exec_out[-1])
				

	tp_file.write('{}]')	
	tp_file.close()


# suite to call performance workload function as per cmd line arguments provided
def run_full_perf_suite(device, runtype_option, pwr_option, trace_option):	
	print("Input: device=%s, runtype=%s, pwr=%s, trace=%s" % (device, runtype_option , pwr_option, trace_option))

	global WAF_tracker
	WAF_tracker = {}
	WAF_tracker['rawNAND_before'] = 0
	WAF_tracker['hostWrites_before'] = 0
	WAF_tracker['rawNAND_delta'] = 0
	WAF_tracker['hostWrites_delta'] = 0

	throughput_workload(device, runtype_option, pwr_option, trace_option)	
	qos_workload(device, runtype_option, pwr_option, trace_option)

	time.sleep(config_data['Constant']["IDLE_BETWEEN_OPERATION"])

	#Generate IR report for FW team
	"""
	cmd = "pwd"
	p_out, p_err = exec_cmd(cmd)
	cmd = config_data['HostCLI']["IR_CMD"] + p_out.strip() + " " + device
	exec_cmd(cmd)
	"""
	
    # We need to run parser.py after lat_parser.py because parser.py is moving the files to new directoary
	cmd = config_data['HostCLI']["CMD_PYTHON"] + " " +  config_data['DependencyFiles']["PARSER_LATENCY"]
	exec_cmd(cmd)

	if runtype_option == "Weekly":
		cmd = "python3 collect_getfeature_identify.py --device={}".format(device)
		exec_cmd(cmd)
		cmd = config_data['HostCLI']["CMD_PYTHON"] + " " + config_data['DependencyFiles']["PARSER_TPUT_QOS"] + " --runtype=Weekly"

	else:
		cmd = config_data['HostCLI']["CMD_PYTHON"] + " " +  config_data['DependencyFiles']["PARSER_TPUT_QOS"]
	exec_cmd(cmd)
	
	
	time.sleep(config_data['Constant']["IDLE_BETWEEN_OPERATION"])
	if pwr_option == "Y":
		#True = run all power states. False = only PS0
		if config_data['Constant']["NEED_ALL_PS"]:
			psCnt = getPS(device)
			config_data["Constant"]["NEED_SEQ_CONSIST"] = "Y"
			config_data["Constant"]["NEED_RND_CONSIST"] = "Y"
			config_data["DailyMetrics"]["seqQD"] = [128]
			config_data["DailyMetrics"]["rndQD"] = [512]
			config_data["DailyMetrics"]["rndBs"] = [4]
			
			for ps in range(1, psCnt):
				cmd = 'sudo nvme set-feature %s -f 2 %s -v %d' % (config_data["CmdLineArguments"]["DEV_NVME"], config_data["CmdLineArguments"]["DEV_NVME"], ps)
				exec_cmd(cmd)
				
				throughput_workload(device, runtype_option, pwr_option, trace_option)	
				time.sleep(config_data['Constant']["IDLE_BETWEEN_OPERATION"])
				
				cmd = config_data['HostCLI']["CMD_PYTHON"] + " " +  config_data['DependencyFiles']["PARSER_TPUT_QOS"] + " --ps=%s" %ps
				exec_cmd(cmd)
	
# main function to read config file and call main suite 
def main(args):
	device = args.device
	runtype = args.runtype
	pwr = args.pwr
	trace = args.trace 

	# read config data from json file
	read_config_file()

	#update config data based on argument passed
	config_data["CmdLineArguments"]["DEVICE"] = args.device
	config_data["CmdLineArguments"]["RUNTYPE"] = args.runtype
	config_data["CmdLineArguments"]["PWR"] = args.pwr
	config_data["CmdLineArguments"]["TRACE"] = args.trace
	config_data["CmdLineArguments"]["DEV_NVME"] = args.device[:-2]

	context_addr = update_context_addr()
	contextAddress = config_data["TestServerEnvironment"]["ROOT_DIR"] + config_data["TestServerEnvironment"]["TEST_LOGS_DIR"] + context_addr
	with open(contextAddress+'/context.json') as f:
		data = json.load(f)
		data = data['task']['properties']
		csv_info = ""
		if config_data["SSDDesc"]["DRIVE_INFO"] not in data:
			for field in config_data["SSDDesc"]["DRIVE_INFO_FIELDS"]:
				csv_info += field + ',unknown\n'
		else:
			drive_info_arr = data[config_data["SSDDesc"]["DRIVE_INFO"]].split(';')
			working_info = ''
			for x in drive_info_arr:
				if context_addr in x:
					working_info = x
					break
			if not working_info:
				return
			working_info = working_info.split(':')[1].strip().strip('[').strip(']').split(',')
			for i, v in enumerate(working_info):
				csv_info += config_data["SSDDesc"]["DRIVE_INFO_FIELDS"][i].strip() + ',' + v.strip() + '\n'
		file = os.path.isfile(config_data["SSDDesc"]["DRIVE_INFO_FILE"])
		if file == False:
			with open(config_data["SSDDesc"]["DRIVE_INFO_FILE"], 'w') as info_file:
				info_file.write(csv_info)

	m = re.match(r".*nvme(\d+)n(\d+)", device)
	cmd = "readlink -f /sys/class/nvme/nvme" + str(m.groups()[0])
	p_out, p_err = exec_cmd(cmd , False)
	#print(p_out) /sys/devices/pci0000:00/0000:00:01.1/0000:01:00.0/nvme/nvme0
	num_chars = 7
	pattern = rf'(.{{{num_chars}}})/nvme/'
	matches = re.findall (pattern,p_out.strip())
	
	with open(config_data["OutputFiles"]["PCI_LOG"], 'a') as f:
		p_out, p_err = exec_cmd(config_data["HostCLI"]["CMD_PCI"] + ' -s ' + matches[0] )
		f.write( '>>' + config_data["HostCLI"]["CMD_PCI"] + ' -s for ' + device + '\n')
		f.write(p_out.strip())
		f.write('\n\n>>End Of ' + config_data["HostCLI"]["CMD_PCI"] + ' -s \n')
		

	#scale cpu governor to performance 
	cmd = config_data['HostCLI']['SCALE_GOVERNOR']
	exec_cmd(cmd)
		
	RTC = datetime.datetime.now()
	print('Start Time:')
	print(RTC)

	# calling perf suite
	run_full_perf_suite(config_data["CmdLineArguments"]["DEVICE"], config_data["CmdLineArguments"]["RUNTYPE"], config_data["CmdLineArguments"]["PWR"], config_data["CmdLineArguments"]["TRACE"] )


if __name__ == "__main__":
	parser = argparse.ArgumentParser(description=__doc__)
	parser.add_argument('--device', type=str, default='/dev/sdX', required=True,
					help='target SSD to test.  e.g. /dev/nvme0n1')
	parser.add_argument('--runtype', type=str, default='Daily', required=False,
					help='P(RD) or E(xtended PRD) (default: P(RD)=Daily)')
	parser.add_argument('--pwr', type=str, default='N', required=False,
					help='0(PS0) or A(ll PS) or N(one) (default: N(one))')
	parser.add_argument('--trace', type=str, default='N', required=False,
					help='Y(es for kernel trace) or N(o) (default: N(o))')
	main(parser.parse_args())
