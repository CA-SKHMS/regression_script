# Copyright (c)  Solidigm Technology Inc.  All rights reserved.
#
#
# File          :   full_parser.py
# version       :   v1.5
# date          :   12/07/2022
# author        :   Anthony Choy @Competitive Analysis (anthony.choy@skhms.com)
# basis         :   Full parser to handle all output files from regression run
# Major changes : 
#           v1.5, 12/15/2022
#               1) Power metric dictionary no longer hard coded and is build dynamically, weekly now works as intended
#               2) Added combine_iops to merge multi-threaded consistency iops logs into 
#               3) Added move_to_master to move files to master server DPE001
#           v1.4.1, 11/21/2022 by Anthony
#               1) Changed pwr metrics dicationary to Orderedict, for ordering in daily_pwr_summary
#           v1.4, 11/15/2022 by Anthony
#               1) @Anthony Choy - 11/15/2022 : Fixed power summary metric ordering
#           v1.3, 06/06/2022 by Anthony
#               1) Added quarch power perf. parsing, dependent on "daily_pwr_summary.csv" being present or not
#               2) Modify power summary file by adding in tPut to each metric and one-Nine
#			v1.4, 09/11/2023 by Rajnish
#				2) Modify code to copy lspci into proper path

import sys
import json
import os
import shutil
import re
import csv
import datetime
import pandas as pd
from collections import OrderedDict
#from pandas.compat import OrderedDict
import subprocess as sub
import numpy as np
import time
from collections import deque
import argparse

root_address = '/root/' # Change to /root/
res_address = '/DTF_results/'
server_regex_list = [r'.*-\dH[0-9]+-\d', r'.*-DPE[0-9]+-\d', r'.*-AMD[0-9]+-\d', r'.*-S[0-9]+-[0-9]+-\d', r'.*-SMDP[0-9]+[A-Z]-\d', r'.*-R6525-[0-9]+-\d',
                      r'.*-Z690A-[0-9]+-\d', r'.*-S620BT-[0-9]+[A-Z]+-\d', r'.*-S111C+-[0-9]+-\d',
                      r'.*-X670E-[0-9]+-\d', r'.*-R6615-[0-9]+-\d', r'.*-R660-[0-9]+-\d', r'.*-S1115S-[0-9]+-\d', r'.*-S221DP-[0-9]+[A-Z]+-\d', r'.*-WRX90E-[0-9]+-\d']
#server_regex_list = [r'.*-\dH[0-9]+-\d', r'.*-DPE[0-9]+-\d', r'.*-AMD[0-9]+-\d', r'.*-S[0-9]+-[0-9]+-\d', r'.*-SMDP[0-9][A-Z]+-\d', r'.*-SMDP[0-9]B+-\d'] #HP: 4H41, DELL: DPE001 or use r'SJFW\d-.*'

qos_array = ['99.000000', '99.900000','99.990000', '99.999000','99.999900', '99.999990','99.999999', '100.000000']
qos_spreadsheet = ['2-nines','3-nines', '4-nines','5-nines','6-nines', '7-nines','8-nines','9-nines']
perf_title = 'R Mix,W Mix,Access Size (KBytes),Access Type,QD (ioDepth x TC),TC,'
qos_title = 'R Mix,W Mix,Access Size (KBytes),Access Type,QD (ioDepth x TC),TC,Percentiles (Nines),'

def read_config_file():
    global config_data 

    # opening and reading the JSON file
    with open("config.json", 'r') as f:
        config_data = json.load(f)

    # Closing file
    f.close()

def get_dirpaths():
    return os.getcwd().split('/')


def update_context_addr():
    dirpaths = get_dirpaths()
    if 'TestFarmTemp' not in dirpaths:
        print ("TestFarmTemp is not in dir path!")
        return
    drive_id = dirpaths.index('TestFarmTemp') + 1
    return dirpaths[drive_id]


def parse_json(filename, type, test_info):
    with open(filename + '.json', 'r+') as f:
        stack = deque()
        lines = [line for line in f]
        for i in range(len(lines)):
            for char in lines[i]:
                if char =='[':
                        stack.append('[')
                elif char == ']':
                        stack.pop()
                elif char == '{':
                        stack.append('{')

                elif char == '}':
                        stack.pop()
        
        count = 1
        while(count < len(lines)):
            last_line = lines[-count]
            if '}' in last_line:
                break
            if ']' in last_line:
                break
            if last_line != '\n':
                last_line = last_line.strip()
                check_key_val = last_line.split(":")
                if len(check_key_val)!= 1:
                    if check_key_val[1] != '':
                        if last_line.strip()[-1] == ",":
                            lines[-count] = lines[-count].replace(",", " ")
                            break
                        else:
                            break
                    else:
                        #not valid, remove
                        lines[-(count+1)] = lines[-(count+1)].replace(",", " ")
                        lines[-count] = "\n"
                        break
                else:
                    #remove if no valid key : value pair
                    lines[-(count+1)] = lines[-(count+1)].replace(",", " ")
                    lines[-count] = "\n"
                    break
            count += 1

        f.seek(0)
        f.truncate()
        for line in lines:
                f.write(line)
        for i in list(stack):
                f.write("\n")
                t = stack.pop()
                if t == "{":
                        f.write("}")
                else:
                        f.write("]")

        f.close()
    if type == 'p':
        with open(filename+'.csv', 'w') as perffile:
            perffile.write(perf_title + test_info['cl'] + ' KIOPS - ' + test_info['server_id'] + ',' + test_info['cl'] + ' MB/s - ' + test_info['server_id'] + '\n')
            with open(filename+'.json') as f:
                try:
                    data = json.load(f)
                    if len(data) > 1:
                        data = data[:-1]
                    for run in data:
                        if not run:
                            break       
                        try:
                            kiops = run["jobs"][0]["read"]["iops"] + run["jobs"][0]["write"]["iops"]
                            bw = run["jobs"][0]["read"]["bw"] + run["jobs"][0]["write"]["bw"]
                            perffile.write(run["jobs"][0]["jobname"] + ',' + str(np.round(kiops/1000, 2)) + ',' + str(np.round(bw/1000*1.024, 2)))
                            perffile.write('\n')
                        except: 
                            print("Error with workload entry, may be incomplete.")
                except:
                    print("Eroor loading json file, file not in correct JSON format.")
    else:
        with open(filename+'.csv', 'w') as qosfile:
            qosfile.write(qos_title + test_info['cl'] + ' read latency - ' + test_info['server_id'] + ',' + test_info['cl'] + ' write latency - ' + test_info['server_id'] + '\n')
            with open(filename+'.json') as f:
                try:
                    data = json.load(f)
                    if len(data) > 1:
                        data = data[:-1]
                    for run in data:
                        if not run:
                            break
                        try:
                            """
                            clat = "clat_ns" if "clat_ns" in run["jobs"][0]["read"] else "clat"
                            to_divide = 1000 if clat == "clat_ns" else 1
                            avgRes = run["jobs"][0]["jobname"] + ',' + '0-nines (avg)' + ','
                            avgRes += str(np.round(run["jobs"][0]["read"][clat]["mean"]/to_divide, 2)) + ',' + str(np.round(run["jobs"][0]["write"][clat]["mean"]/to_divide, 2)) + '\n'
                            qosfile.write(avgRes)

                            for i in range(len(qos_array)):
                                qosRes = run["jobs"][0]["jobname"] + ','
                                if run["jobs"][0]["jobname"].startswith("100"):
                                    qosRes += qos_spreadsheet[i] + ',' + str(np.round(run["jobs"][0]["read"][clat]["percentile"][qos_array[i]]/to_divide, 2))
                                    qosRes += ',0' + '\n'
                                elif run["jobs"][0]["jobname"].startswith("0"):
                                    qosRes += qos_spreadsheet[i] + ',0'
                                    qosRes += ',' + str(np.round(run["jobs"][0]["write"][clat]["percentile"][qos_array[i]]/to_divide, 2)) + '\n'
                                else:
                                    qosRes += qos_spreadsheet[i] + ',' + str(np.round(run["jobs"][0]["read"][clat]["percentile"][qos_array[i]]/to_divide, 2))
                                    qosRes += ',' + str(np.round(run["jobs"][0]["write"][clat]["percentile"][qos_array[i]]/to_divide, 2)) + '\n'
                                qosfile.write(qosRes)
                            maxRes = run["jobs"][0]["jobname"] + ',' + 'Max' + ',' 
                            maxRes += str(np.round(run["jobs"][0]["read"][clat]["max"]/to_divide, 2)) + ',' + str(np.round(run["jobs"][0]["write"][clat]["max"]/to_divide, 2)) + '\n'
                            qosfile.write(maxRes)
                            """
                            clat = "clat_ns" if "clat_ns" in run["jobs"][0]["read"] else "clat"
                            to_divide = 1000 if clat == "clat_ns" else 1
                            jobname = run["jobs"][0]["jobname"]
                            """
                            if int(jobname.split(',')[4]) != 1:
                                jobname = jobname.split(',')
                                jobname[5] = '8'
                                jobname = ','.join(jobname)
                            """
                            avgRes = jobname + ',' + '0-nines (avg)' + ','
                            avgRes += str(np.round(run["jobs"][0]["read"][clat]["mean"]/to_divide, 2)) + ',' + str(np.round(run["jobs"][0]["write"][clat]["mean"]/to_divide, 2)) + '\n'
                            qosfile.write(avgRes)

                            for i in range(len(qos_array)):
                                qosRes = jobname + ','
                                if run["jobs"][0]["jobname"].startswith("100"):
                                    qosRes += qos_spreadsheet[i] + ',' + str(np.round(run["jobs"][0]["read"][clat]["percentile"][qos_array[i]]/to_divide, 2))
                                    qosRes += ',0' + '\n'
                                elif run["jobs"][0]["jobname"].startswith("0"):
                                    qosRes += qos_spreadsheet[i] + ',0'
                                    qosRes += ',' + str(np.round(run["jobs"][0]["write"][clat]["percentile"][qos_array[i]]/to_divide, 2)) + '\n'
                                else:
                                    qosRes += qos_spreadsheet[i] + ',' + str(np.round(run["jobs"][0]["read"][clat]["percentile"][qos_array[i]]/to_divide, 2))
                                    qosRes += ',' + str(np.round(run["jobs"][0]["write"][clat]["percentile"][qos_array[i]]/to_divide, 2)) + '\n'
                                qosfile.write(qosRes)
                            maxRes = jobname + ',' + 'Max' + ',' 
                            maxRes += str(np.round(run["jobs"][0]["read"][clat]["max"]/to_divide, 2)) + ',' + str(np.round(run["jobs"][0]["write"][clat]["max"]/to_divide, 2)) + '\n'
                            qosfile.write(maxRes)
                        
                        except:
                            print("QoS workload entry error, incomplete data")
                except:
                    print("Error loading json file, file not in correct JSON format.")


######This function transform Qos_WR and Qos_DR to the modified Qos having 36 metric#####
def daily_reg_perf_metric_QoS(filename, test_info):
    data = pd.read_csv(filename + '.csv',index_col ="Percentiles (Nines)")
    if "7-nines" in data.index and "8-nines" in data.index and "9-nines" in data.index:
        data.drop(["7-nines","8-nines","9-nines"], inplace = True)  #Removing the 7,8,9 percentiles (nines) value
    data= data.loc[~(data['Access Size (KBytes)'] > 4)]    #Considering only Block_size= 4KB
    data =data.loc[data['R Mix'].isin([100,70,0])]  

    data[test_info['cl'] + ' read latency - '+ test_info['server_id']]=np.round(data[test_info['cl'] + ' read latency - '+ test_info['server_id']]).astype(int)   # converting ns to us and np.rounding off 
    data[test_info['cl'] + ' write latency - ' + test_info['server_id']]=np.round(data[test_info['cl'] + ' write latency - ' + test_info['server_id']]).astype(int)

    data = data.reset_index()
    data.reset_index(drop=True, inplace=True)
    data= data[ ['R Mix', 'W Mix', 'Access Size (KBytes)' ,'Access Type' , 'QD (ioDepth x TC)' , 'TC' , 'Percentiles (Nines)' , 
        test_info['cl'] + ' read latency - '+ test_info['server_id'] , test_info['cl'] + ' write latency - ' + test_info['server_id'] ]]
    data.columns=['Read Mix(%)', 'Write Mix(%)', 'Block Size (KB)' ,'Access Type' , 'QD (ioDepth x TC)' , 'TC' , 'Percentiles' , 
        test_info['cl'] + ' Read Latency(us) - '+ test_info['server_id'], test_info['cl'] + ' Write Latency(us) - '+ test_info['server_id'] ]
    export_csv = data.to_csv (r'metric_daily_qos.csv', index = None, header=True)   #exporting the data to a new file
    df_to_list= data.values.tolist()
    return df_to_list
    
    
####This function transform TP_WR to modified TP_DR with 10 metrics
def daily_reg_perf_metric_TP(filename, test_info):
    data = pd.read_csv(filename + '.csv')
    data =data.loc[data['R Mix'].isin([100,70,0]) & data['QD (ioDepth x TC)'].isin([1,128,256])]
    data_ran =data.loc[data['Access Type'].isin(['random']) & data['Access Size (KBytes)'].isin([4]) & data['QD (ioDepth x TC)'].isin([1,256]) ]
    data_seq= data.loc[data['Access Type'].isin(['sequential']) & data['Access Size (KBytes)'].isin([128]) & data['QD (ioDepth x TC)'].isin([1,128]) ]
    frames= [ np.round(data_seq,1),np.round(data_ran,1) ]

    result = pd.concat(frames)
    result.columns=['Read Mix(%)', 'Write Mix(%)','Block Size (KB)',
                           'Access Type' , 'QD (ioDepth x TC)','TC' ,
                           test_info['cl'] + ' K IOPS - ' + test_info['server_id'], test_info['cl'] + ' MB/s - ' + test_info['server_id']]
    seq_read= result.values.tolist()
    export_csv = result.to_csv (r'metric_daily_tp.csv', index = None, header=True)
    
    return seq_read
     
     
###this function forms the primary metrics by extracting the values form Qos and TP table####
def primary_perf_metric(data_Tp, data_Qos, test_info):
    primary_metrics = ['seq_read','seq_write','ran_read','ran_write','ran_mix','RR_lat_avg_us']
    p_metrics = {metric: '' for metric in primary_metrics}
    for data in data_Tp:
        if data[3] == "sequential":
            if data[0] == 100:
                #do seq_read
                if data[4] == 128:
                    p_metrics['seq_read'] = data[7]
            else:
                #do seq_write
                if data[4] == 128:
                    p_metrics['seq_write'] = data[7]
        else:
            if data[0] == 100:
                if data[4] == 256:
                    p_metrics['ran_read'] = np.round(data[6],1)
            elif data[0] == 0:
                if data[4] == 256:
                    p_metrics['ran_write'] = np.round(data[6])
            else:
                if data[4] == 256:
                    p_metrics['ran_mix'] = np.round(data[6])
    for data in data_Qos:
        if data[0] == 100: 
            if data[4] == 1:
                if "avg" in data[6]:
                    p_metrics['RR_lat_avg_us'] = data[7]

    """
    seq_read= data_Tp[1][7]
    seq_write =data_Tp[3][7]
    ran_read= np.round(data_Tp[5][6],1)
    ran_write=np.round(data_Tp[7][6],1)
    ran_mix=np.round(data_Tp[9][6],1)
    RR_lat_avg_us=data_Qos[0][7]
    """
    data = OrderedDict()
    data['Primary Performance Metric'] = ['Sequential Read (MB/s)', 'Sequential Write (MB/s)',
                                      'Random Read (K IOPs)', 'Random Write (K IOPs)', 'Random Mixed 70:30 (K IOPs)',
                                     '4KB RR Latency -Avg(us)']

    
    data[test_info['cl'] + ' Daily - ' + test_info['server_id']] = [p_metrics['seq_read'], p_metrics['seq_write'], 
                                    p_metrics['ran_read'], p_metrics['ran_write'],
                                    p_metrics['ran_mix'],p_metrics['RR_lat_avg_us']]
    #data[test_info['cl'] + ' Daily - ' + test_info['server_id']] = [seq_read, seq_write, ran_read, ran_write, ran_mix,RR_lat_avg_us]
    data['Remarks'] = [' ',' ',' ', ' ',' ',' ']
    df = pd.DataFrame(data)

    export_csv = df.to_csv (r'metric_primary.csv', index = None, header=True)

def get_test_info():
    p = sub.Popen("hostname", shell=True, stdout=sub.PIPE, stderr=sub.PIPE, universal_newlines=True)
    p_out, p_err = p.communicate()
    host = p_out.strip()[6:].lower()    
    

    dirpaths = get_dirpaths()
    server = ''
    for regex in server_regex_list:
        r = re.compile(regex)
        tmp = list(filter(r.match, dirpaths))
        if tmp:
            server = tmp
    server_info = server[0].split('-')
    server_id = server_info[1]
    print("server_info = {}".format(server_info))

    if host.startswith("s620bt") or host.startswith("s221dp"):
        drive_id = int(server_info[3]) + 1
    else:
        drive_id = int(server_info[2]) + 1 # 1 indexed

    user_capacity = ''
    cl = ''
    with open('drive_info.csv', 'r') as f:
        reader = csv.reader(f)
        for rows in reader:
            if rows[0] == 'user capacity':
                user_capacity = rows[1]
            if rows[0] == 'firmware CL':
                cl = rows[1]
    return {
        'server_id': server_id,
        'drive_id': drive_id,
        'user_capacity': user_capacity,
        'cl': cl
    }

def move_to_master(filename, prefix, server, cl):
    #DPE001:/DTF_results/power
    path = config_data["Constant"]["MASTER_PWR_PATH"]
    prefix += filename
    
    if config_data["CmdLineArguments"]["PS"] != 0:
        path += "/" + str(cl) + "_ps{}".format(config_data["CmdLineArguments"]["PS"])
    else:
        path += "/" + str(cl)
    if "Z690A" in server or "S111C" in server or "X670E" in server:
        path += "/gen5"
    if "S620BT" in server or "S1014" in server or "R6525" in server:
        path += "/gen4"
    if "DPE" in server:
        path +="/gen3"

    #create CL named directory if it doesn't already exist
    cmd = "ssh DPE001 mkdir -p {}".format(path[7:])
    exec_cmd(cmd)

    cmd = "sudo scp " +  filename +  " " + path + "/" + prefix
    exec_cmd(cmd)


def move_files():
    test_info = get_test_info()
    server_id = test_info['server_id']
    drive_id = test_info['drive_id']

    now = datetime.datetime.now()
    date_id = ('' if now.month>9 else '0') + str(now.month) + ('' if now.day>9 else '0') + str(now.day) + str(now.year)
    platform_level_folder = server_id + '_' + date_id
    
    if config_data["CmdLineArguments"]["RUNTYPE"] == "Weekly":
        platform_level_folder += '_W_'
    else:
        platform_level_folder += '_D_'
    run_id = 1
    while os.path.exists(res_address + platform_level_folder + str(run_id) + '/' + str(drive_id)):
        run_id += 1
    platform_level_folder = res_address + platform_level_folder + str(run_id)

    if config_data["CmdLineArguments"]["PS"] != 0:
        platform_level_folder += "_ps{}".format(config_data["CmdLineArguments"]["PS"])
    

    if not os.path.exists(res_address): 
        # create DTF_results directory
        os.mkdir(res_address, 0o777)
    if not os.path.exists(platform_level_folder): #platform_level_folder not exist
        # create DTF_results/ServerID_MMDDYYYY_W(/D)_runID
        os.mkdir(platform_level_folder, 0o777)

    drive_level_folder = platform_level_folder + '/' + str(drive_id)
    os.mkdir(drive_level_folder, 0o777)
    output_folder = drive_level_folder + '/output'
    if not os.path.exists(output_folder): 
        os.mkdir(output_folder, 0o777)
    
    contextAddress = root_address + 'TestFarmLogs/' + update_context_addr()
    with open(contextAddress+'/context.json', 'r+') as f:
        context_data = f.read()
        data = json.loads(context_data, object_pairs_hook=OrderedDict)
        data['path'] = output_folder
        f.seek(0)
        json.dump(data, f, indent=4)
        f.truncate()
    user_capacity = test_info['user_capacity']
    cl = test_info['cl']
    if config_data["CmdLineArguments"]["PS"] != 0:
        prefix = str(cl) + "_ps{}".format(config_data["CmdLineArguments"]["PS"]) + '_' + str(server_id) + '_' + date_id + '_D_' + str(run_id) + '_' + str(drive_id) + '_' + str(user_capacity) + '_'
    else:
        prefix = str(cl) + '_' + str(server_id) + '_' + date_id + '_D_' + str(run_id) + '_' + str(drive_id) + '_' + str(user_capacity) + '_'
    Filenames = [pos_file for pos_file in os.listdir('./') if pos_file.endswith('.csv')]

    for filename in Filenames:
        if config_data["CmdLineArguments"]["PS"] != 0:
            new_filename = output_folder + '/' + str(cl) + "_ps{}".format(config_data["CmdLineArguments"]["PS"]) + '_' + str(user_capacity) + '_' + filename
            pre = str(cl) + "_ps{}".format(config_data["CmdLineArguments"]["PS"]) + '_' + str(user_capacity) + '_'
        else:
            new_filename = output_folder + '/' + str(cl) + '_' + str(user_capacity) + '_' + filename
            pre = str(cl) + '_' + str(user_capacity) + '_'

        if filename == 'tp.csv' or filename == 'qos.csv' or "golden_metrics" in filename or "identify_output.csv" in filename or "getfeature_processed_output.csv" in filename or "getfeature.csv" in filename:
            if config_data["Constant"]["MOVE_PWR_DATA"]:
                move_to_master(filename, prefix, server_id, cl)
            os.rename(filename, output_folder + '/' + prefix + filename)
        elif filename == 'drive_info.csv':
            shutil.copyfile(filename,output_folder + '/' + filename)
        elif "pwr" in filename or 'logpage' in filename or 'top' in filename:
            if config_data["Constant"]["MOVE_PWR_DATA"]:
                move_to_master(filename, pre, server_id, cl)
            os.rename(filename,new_filename)
        elif 'metric' in filename:
            os.rename(filename, new_filename)
        elif 'qos_max' in filename:
            os.rename(filename, new_filename)
        elif 'iops' in filename:
            if config_data["Constant"]["MOVE_PWR_DATA"]:
                move_to_master(filename, pre, server_id, cl)
            os.rename(filename, drive_level_folder + '/' + filename)
        else:
            os.rename(filename, output_folder + '/' + filename)

    Filenames = [pos_file for pos_file in os.listdir('./') if pos_file.endswith('.log') or pos_file.endswith('.json') or pos_file.endswith('.csv_old') or pos_file.endswith('.ir') or pos_file.endswith('.txt')]# do we need to move parser.py? or 'parser' in pos_file
    for filename in Filenames:
        if 'logpage' in filename:
            os.rename(filename, output_folder + '/' + prefix + filename)
        elif filename == 'config.json':
            shutil.copyfile(filename,output_folder + '/' + filename)
        elif filename == 'lspci.txt':
            move_to_master(filename, pre, server_id, cl)
            shutil.copyfile(filename,output_folder + '/' + filename)
        else:
            os.rename(filename, drive_level_folder + '/' + filename)

    Filenames = [pos_file for pos_file in os.listdir('./') if 'lspci' in pos_file]
    for filename in Filenames:
        os.rename(filename, output_folder + '/' + server_id + '_' + date_id + '_' + filename)

    if config_data["Constant"]["SEND_REGR_EMAIL"]:
        cmd = "python3.10 regr_check.py {}".format(output_folder)
        exec_cmd(cmd)
        cmd = "ssh sysint@S1115S-01 'sudo python3.10 /DTF_results/regr_email.py /home/sysint/Desktop/status_msg.txt'"
        exec_cmd(cmd)

    return platform_level_folder


def append_consistency(filename, item):
    logs = [pos_file for pos_file in os.listdir('./') if pos_file.startswith(item) and re.match(r"^.+(iops.\d+\.log)$", pos_file)]
    if len(logs) != 0:
        reads = []
        writes = []
        mix_reads = []
        mix_writes = []
        for log in logs:
            with open(log, 'r') as f:
                lines = f.readlines()

                for index, line in enumerate(lines):
                    arr = line.split(',')
                    i = index//2 if item=='mix' else index
                    if arr[2].strip() == '0':
                        if i == len(reads):
                            reads.append(int(arr[1]))
                        else:
                            reads[i] += int(arr[1])
                    else:
                        if i == len(writes):
                            writes.append(int(arr[1]))
                        else:
                            writes[i] += int(arr[1])
        data = reads if len(reads)!=0 else writes
        data.pop() # sometimes not all threads has the last data recorded.
        data.sort()
        length = len(data)  
        if length:
            avg = float(sum(data)) / float(length)
            index = int(length * (100 - 99.9)/100)
            ssiops999 = data[index]
            consistent = int(ssiops999) * 100.0 / avg
        else:
            consistent = 0
        with open(filename, 'a') as f:
            f.write(item + ',,,,,,' + str(consistent) +'\n')

def exec_cmd(command):

    p = sub.Popen(command, shell=True, stdout=sub.PIPE, stderr=sub.PIPE, universal_newlines=True)
    p_out, p_err = p.communicate()


    return [p_out, p_err]

def send_to_DB(platform_level_folder):
    pass

def parse_qos_max(filename):
    book = {}
    logs = [pos_file for pos_file in os.listdir('./') if re.match(r"^.+(clat.\d+\.log)$", pos_file)]
    for log in logs:
        with open(log, 'r') as f:
            key = re.sub(r"_clat.\d+\.log", '', log)
            if key not in book:
                book[key] = []
            working_metric = book[key]
            lines = f.readlines()
            for i, line in enumerate(lines):
                arr = line.split(',')
                if key.split(',')[0] in ['0', '100']:
                    if arr[2].strip() == '0':
                        if len(working_metric) == i:
                            working_metric.append([int(arr[1]), 0])
                        else:
                            working_metric[i][0] = max(working_metric[i][0], int(arr[1]))
                    else:
                        if len(working_metric) == i:
                            working_metric.append([0, int(arr[1])])
                        else:
                            working_metric[i][1] = max(working_metric[i][1], int(arr[1]))
                else:
                    if arr[2].strip() == '0':
                        if len(working_metric) == i//2:
                            working_metric.append([int(arr[1]), 0])
                        else:
                            working_metric[i//2][0] = max(working_metric[i//2][0], int(arr[1]))
                    else:
                        if len(working_metric) == i//2:
                            working_metric.append([0, int(arr[1])])
                        else:
                            working_metric[i//2][1] = max(working_metric[i//2][1], int(arr[1]))

    with open(filename, 'a') as f:
        f.write('read ratio, write ratio, access size (KB), access type, QD (ioDepth x TC), TC, read/write latency\n')
        for k,v in book.iteritems():
            f.write(k + ',read,' + ','.join([str(i[0]) for i in v]) + '\n')
            f.write(k + ',write,' + ','.join([str(i[1]) for i in v]) + '\n')

def to_full_name(metric):
    if metric == "idle":
        return "idle"
    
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

def add_consistency_pwr():
    with open("daily_pwr_summary.csv", "r+") as pwr_File:
        with open("daily_pwr_consist_summary.csv","r") as consis_File:
            pwr_data = pwr_File.readlines()
            consis_data = consis_File.readlines()
            for i in range(2, len(consis_data)):
                pwr_data.append(consis_data[i])
            
            pwr_File.seek(0,0)
        
            for line in pwr_data:
                pwr_File.write(line)

def parse_pwr_summary():
    with open("daily_pwr_summary.csv", "r+") as pwr_File:
        with open("tp.csv","r") as tp_File:
            try:
                tp_data = tp_File.readlines()
                pwr_data = pwr_File.readlines()
                sorted_data = []
                metric_with_vals = OrderedDict()
                CORNER_METRICS = [  "128KB Sequential Write QD128", "128KB Sequential Read QD128", "4KB Random Write QD512", "4KB Random Read QD512", "4KB Random 70_30 QD512"]
                
                #process through tp file to grab tp vals and update dictionary with it
                for line in tp_data[1:]:
                    full_metric_name = to_full_name(line.split(',')[:6])
                    
                    throughput = None
                    line_split = line.split(',')
                    if line_split[3] == 'sequential':
                        throughput = line_split[-1].replace('\n','')
                    else:
                        throughput = line_split[-2]
                    metric_with_vals[full_metric_name] = throughput

                HEADER_INDEX = 3
                if pwr_data[2].split(',')[0] != "idle":
                    HEADER_INDEX = 2

                #pull summary data and update it with throughput and store in dict
                for i in range(HEADER_INDEX,len(pwr_data)):
                    line_to_list = pwr_data[i].split(',')
                    metric = line_to_list[0]
                    if metric in metric_with_vals.keys():
                        #line_to_list[1] = throughput
                        line_to_list[1] = metric_with_vals[metric]
                        #line_to_list.append(line_to_list[-1])
                        tput_w = "{:.2f}".format(float(line_to_list[1]) / float(line_to_list[3]))
                        line_to_list[-2] = tput_w
                    metric_with_vals[metric] = ','.join(line_to_list[1:])
                

                headers = pwr_data[0:HEADER_INDEX]
                
                #headers[1] will contain column names; need to add tput per w in
                """
                headers[1] = headers[1].split(',')
                headers[1].append(headers[1][-1])
                headers[1][-2] = "Throughput/ W"
                headers[1] = ','.join(headers[1])
                """
                #store metrics and vals in the correct order then write to file
                for header in headers:
                    sorted_data.append(header)
                
                
                for metric in CORNER_METRICS:
                    if metric in metric_with_vals.keys():
                        if len(metric_with_vals[metric].split(',')) > 1:
                            formated_line = metric + ',' + metric_with_vals[metric]
                            sorted_data.append(formated_line)
                            metric_with_vals[metric] = None
                
                for m in metric_with_vals.keys():
                    if metric_with_vals[m] != None:
                        if len(metric_with_vals[m].split(',')) > 1:
                            formated_line = m + ',' + metric_with_vals[m]
                            sorted_data.append(formated_line)

                pwr_File.seek(0,0)
                for line in sorted_data:
                    pwr_File.write(line)
            except Exception as e:
                print("Power Summary Parsing Error: \n{}".format(e))


def combine_iops_logs():
    for metric in ['sr', 'sw', 'rr', 'rw', 'mix']:
        try:
            FIRST = True
            filenames = [ pos_file for pos_file in os.listdir('./') if metric in pos_file]
            num_files = len(filenames)
            if num_files > 0:
                headers = ["Time","IOPS","R/W","Offset", "Priority"]
                combined =  pd.DataFrame()
                for i in range(num_files):
                    df = pd.read_csv(filenames[i],header=None)
                    df.columns = headers
                    if FIRST:
                        combined = df.copy()
                        FIRST = False
                    df.drop('Time', axis=1, inplace=True)
                    combined = pd.concat([combined,df], axis=1)

                new_df = []
                for i in range(len(combined)):
                    first_iops = 5
                    total = 0
                    combined_list = combined.iloc[i].values.tolist()
                    for j in range(num_files):
                        total += combined_list[first_iops]
                        first_iops+=4
                    combined_list[1] = total
                    new_df.append(combined_list)
                new_df = pd.DataFrame(new_df)
                column_names = ["Time", "IOPS.all", "R/W", "Offset", "Priority"]
                
                for i in range(num_files):
                    column_names.append("IOPS.{}".format(i))
                    column_names.append("R/W.{}".format(i))
                    column_names.append("Offset.{}".format(i))
                    column_names.append("Priority.{}".format(i))
                new_df.columns = column_names

                for log in filenames:
                    os.remove(log)

                new_df.to_csv("{}_iops_combined.csv".format(metric), index=False)
        except Exception as e:
            print("Combine IOPS logs error: \n{}".format(e))

def format_golden_metrics():
	full_RMix = []
	full_WMix = []
	split_RWMix = []
	headers_idle_consistency = []
	IDLE_PWR_INDEX = 5
	#format tp.csv
	with open("tp.csv","r") as tp_file:
		lines = tp_file.readlines()
		for c,metric in enumerate(lines):
			metric = metric.strip().split(',')
			
			if c == 0:
				headers_idle_consistency.append(metric)
				if len(metric) > 8:
					IDLE_PWR_INDEX = 6
				continue
			if c >= (len(lines) - IDLE_PWR_INDEX):
				headers_idle_consistency.append(metric)
				continue
			
			#Split metrics by correlating Rmix (100 read; 100 write; mixed)
			if int(metric[0]) == 100:
				full_RMix.append(metric)
			elif int(metric[0]) == 0:
				full_WMix.append(metric)
			else:
				split_RWMix.append(metric)
		#sort all RMix by (Access size -> Acess Type -> QD)
		full_RMix = sorted(full_RMix, key = lambda x:(int(x[2]), x[3], int(x[4])))
		
		full_WMix = sorted(full_WMix, key = lambda x:(int(x[2]), x[3], int(x[4])))
		
		split_RWMix = sorted(sorted(split_RWMix, key = lambda x: int(x[4])), key = lambda x: int(x[0]), reverse=True) 

		#combine sorted list 
		sorted_metrics = full_RMix + split_RWMix + full_WMix

		with open("golden_metrics_tp.csv","w") as golden_tp_out:
			golden_tp_out.write(','.join(headers_idle_consistency[0]) + '\n')			

			if IDLE_PWR_INDEX != 5:			
				golden_tp_out.write(','.join(headers_idle_consistency[-1]) + '\n')
				headers_idle_consistency.pop()

			for metric in sorted_metrics:
				golden_tp_out.write(','.join(metric) + '\n')
			for consis in headers_idle_consistency[1:]:
				golden_tp_out.write(','.join(consis) + '\n')

		
	#format qos.csv
	QoS_metrics = []
	with open ("qos.csv","r") as qos_file:
		lines = qos_file.readlines()
		for c, metric in enumerate(lines):
			metric = metric.strip().split(',')
			if c == 0:
				continue
			if 'Max' in metric:
				continue
			QoS_metrics.append(metric)
		#sort qos metrics by WMix [#1]
		QoS_metrics = sorted(QoS_metrics, key= lambda x: int(x[1]))
	
		with open ("golden_metrics_qos.csv", "w") as golden_qos_out:
			golden_qos_out.write(lines[0])
			
			for metric in QoS_metrics:
				golden_qos_out.write(','.join(metric) + '\n')
                    



def main(args):

    read_config_file()
    config_data["CmdLineArguments"]["RUNTYPE"] = args.runtype
    config_data["CmdLineArguments"]["PS"] = int(args.ps)

    contextAddress = root_address + 'TestFarmLogs/' + update_context_addr()
    
    drive_id = contextAddress[-1]
    test_info = get_test_info()
    
    Filenames = [pos_file[:-5] for pos_file in os.listdir('./') if pos_file.endswith('.json')]  

    for filename in Filenames:
        if 'tp' in filename.lower():
            parse_json(filename, 'p', test_info)
        elif 'qos' in filename.lower():
            parse_json(filename, 'q', test_info)
        else:
            print (filename + ' not processed')

    data_Tp = data_Qos = pd.DataFrame()
    for filename in Filenames:
        if 'tp' in filename.lower():
            data_Tp = daily_reg_perf_metric_TP(filename, test_info)
        elif 'qos' in filename.lower():
            data_Qos = daily_reg_perf_metric_QoS(filename, test_info)

    if "daily_pwr_consist_summary.csv" in os.listdir('./'):
        add_consistency_pwr()
    
    if "daily_pwr_summary.csv" in os.listdir('./'):
        parse_pwr_summary()

    primary_perf_metric(data_Tp, data_Qos, test_info)
    

    for item in ['sr', 'sw', 'rr', 'rw', 'mix']:
        append_consistency('tp.csv', item)
    
    if config_data["Constant"]["NEED_SEQ_CONSIST"] == "Y" or config_data["Constant"]["NEED_RND_CONSIST"] == "Y":
        combine_iops_logs()

    if "daily_pwr_summary.csv" in os.listdir('./'):
        cmd = "python reformat.py"
        exec_cmd(cmd)
        
    if config_data["CmdLineArguments"]["RUNTYPE"] == "Weekly":
        format_golden_metrics()

    platform_level_folder = move_files()

    #time.sleep(30)

    

    #send_to_DB(platform_level_folder)
if __name__== "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--runtype', type=str, default='Daily', required=False,
                    help='P(RD) or E(xtended PRD) (default: P(RD)=Daily)')
    parser.add_argument('--ps', type=str, default='0', required=False,
                    help='P(RD) or E(xtended PRD) (default: P(RD)=Daily)')
    main(parser.parse_args())
