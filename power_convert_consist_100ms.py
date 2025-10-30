# Copyright (c)  Solidigm Technology Inc.  All rights reserved.
#
#
# File                  :       process_pwr.py
# version               :       v1.0
# date                  :       3/24/2023
# author                :       Rajnish Mishra @Competitive Analysis (rajnish.mishra@skhms.com, rajnish.mishra@solidigmtechnology.com)
# basis                 :       This wwil convert raw pwr data into 100ms avg, max and min data
# Major changes : 
#                       1) @Rajnish - 3/24/2023 : First version to parse data raw power data and convert into 100ms avg, max and min data
#


import sys
import csv 
from re import search
import pandas as pd
import subprocess as sub

OUT_F_1SEC = "pwr_1s.csv"
OUT_F_SUMMARY = "pwr_summary.csv"

#Every adjust interval fixes the diff caused by 65536us interval sample
#   1800sec workload = 1.048*1800 = 1887.4sec 
#      => Will generate 87sec gap at the end, gradually increasing.
#   To make 87sec gap into 0, 
#         we reduce some slots use 16 samples for 1sec, and some use 10 samples for 1sec
#         the ratio of (16, 10) samples will be (0.875, 0.125) or
#                                               (1575sec, 225sec) for 1800sec case
#         Repeating samples of (7x16+1x10) unit.
#           At the end of 1800sec, it will be 1798.9632us with a gap of 1.0368sec.
power_collection_interval = 64  #64 or 65536

if power_collection_interval == 65536:  
    INTERVAL_1SEC_MAIN = 16 #   16*65536 = 1.048576 sec
    INTERVAL_1SEC_ADJUST = 10 # 10*65536 = 0.65536 sec
    ADJUST_1SEC = 7 # 7 x MAIN + 1 x ADJUST = 7.995 sec  Every 8sec will generate 0.005sec gap.
elif power_collection_interval == 64:  
    INTERVAL_1SEC_MAIN = 1562    #   15625*64 = 1.00 sec
    INTERVAL_1SEC_ADJUST = 1562    #just to maintain the same logic as above
    ADJUST_1SEC = 1  # 1 x MAIN + 1 x ADJUST, just to maintain the same logic as above 

CURRENT_SEC_LIMIT = 250 #Power Collection Duration: Max Duration is during consistency collection time of 1800/3600sec 

wl_name =[]
cl_name=''
capacity=''
output_file = 'daily_pwr_consist_100ms.csv'
print(output_file)
if (len(sys.argv) != 2):
    print("Usage: pwr_conversion.py input_file_name")
else:

#Input file must contain two columns, Time stamp and power value. Interval=65536us. 
    IN_F = sys.argv[1]
    print('Input File=' + IN_F)
    sec_count=0
    metric_count=0
    do_sec_calculation = 0
    adjust_sec_count = 0
    with open(IN_F, 'r') as file:
        csv_data = csv.reader(file, delimiter=',')
        for attributes in csv_data:
            if (not attributes[0].isnumeric() and attributes[0] != 'CL' ): #Workload Name
            #if (not attributes[0].isnumeric() and attributes[0].__contains__ ): #Workload Name    
                print(attributes[0]);
                #print(attributes[0].index("C")) 
                if "CL" in attributes[0]:
                    #print(attributes[0]);
                    #print(attributes[1]);
                    cl_name = attributes[0]
                    capacity = attributes[1]
                    #print("Exists")
                else:
                    #print("Does not exist")
                    out_f = open(attributes[0]+'.csv', 'w')
                    out_f.write(attributes[0] + ',' + cl_name + ',' + capacity + ',' + ' '+ '\n')
                    
                    out_f.write('Time (100ms), Max, Avg, Min\n')
                    wl_name.append(attributes[0])
                #out_f_s = open(attributes[0]+'_summary.csv', 'w')
                interval_start=0
                max_metric = 0 
                min_metric = 999999
                avg_metric = 0
                sec_count = 0
                adjust_period = 0
                #out_f.write('Time (100ms), Max, Avg, Min\n')
                interval_cnt=0
                max=0
                min=999999
                sum = 0
            else: # number
                attr_num = [eval(i) for i in attributes]
                if len(attributes) == 1:
                     #print("LLLL", attributes, len(attributes) )
                     continue

#                print(interval_cnt, attr_num)

                sum = sum + attr_num[1]
                if attr_num[1] > max:
                    max = attr_num[1]
                if attr_num[1] < min:
                    min = attr_num[1];
                if (adjust_period == 0): #Main 1sec
                    if (interval_cnt >= (INTERVAL_1SEC_MAIN - 1)): #data end for 1sec
                            do_sec_calculation = 1
                else: #Adjust 1sec
                    if (interval_cnt >= (INTERVAL_1SEC_ADJUST - 1)): #data end for 1sec
                            do_sec_calculation = 1
                            adjust_period = 0

                interval_cnt = interval_cnt + 1

                if (do_sec_calculation == 1): #data end for 1sec
                    do_sec_calculation = 0
                    sec_count = sec_count + 100
                    avg = float (sum / interval_cnt)
                    out_line = "{:4d}, {:4f}, {:4f}, {:4f} \n".format(sec_count, max, avg, min)
#                   print(out_line)
                    out_f.write(out_line)
                    interval_cnt = 0
                    sum = 0 
                    max=0
                    min=999999
                    if (max_metric < max):
                            max_metric = max
                    if (min_metric > min):
                            min_metric = min
                    avg_metric = avg_metric + avg

                    adjust_sec_count = adjust_sec_count + 1
                    if (adjust_sec_count > ADJUST_1SEC):  
                            adjust_period = 1
                            adjust_sec_count = 0
                            
    avg_metric = float (avg_metric / sec_count)
    out_line = "{:4f}, {:4f}, {:4f} \n".format(max_metric, avg_metric, min_metric)
    #out_f_s.write(out_line)
    out_f.close()
    #out_f_s.close()
    print(wl_name)
    df_temp_list = []

    

    for wl_file in wl_name:
        print(wl_file+'.csv')
        df = pd.read_csv(wl_file+'.csv')
        #print(df)
        df_temp_list.append(df)

    #print(df_temp_list)
    all_df = pd.concat(df_temp_list, axis=1)
    #print(all_df)
    #all_df = all_df.loc[:, ~all_df.columns.str.contains('^Unnamed')]
    
    all_df.to_csv(output_file, index=False)

    for wl_file in wl_name:
        print("delelete " + wl_file+'.csv')

        cmd = ' rm -rf  ' + wl_file+'.csv'
        print (cmd)
        p = sub.Popen(cmd, shell=True, stdout=sub.PIPE, stderr=sub.PIPE)
        p_out, p_err = p.communicate()
