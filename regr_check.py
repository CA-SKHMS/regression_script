import os
import smtplib
import argparse
import csv
import glob
import subprocess as sub
import re
from datetime import date


MASTER_SERVER = 'S1115S-01' 
PRIMARY_METRICS = ["sr", "sw" ,"rw" ,"rr", "mix"]

LOGPAGE_ATTR = ["Warning Composite Temperature Time", 
                "Thermal Management Temperature 1 Transition Count", 
		"Thermal Management Temperature 2 Transition Count",
		"DA HRR"]

def exec_cmd(command):

    p = sub.Popen(command, shell=True, stdout=sub.PIPE, stderr=sub.PIPE, universal_newlines=True)
    p_out, p_err = p.communicate()


    return [p_out, p_err]

def print_lnksta_lines(lspci_file):
    result = ""
    # Read and print lines starting with "LnkSta"
    try:
        with open(lspci_file, 'r') as file:
            lines = file.readlines()
        
        for line in lines:
            if line.strip().startswith("LnkSta:"):
                result = result + line.strip() + " \n"
    except FileNotFoundError:
        print(f"Error: The file {lspci_file} was not found.")
    except Exception as e:
        print(f"An error occurred: {e}")

    return result


def find_files_ending_with_pattern(directory, pattern):
    # Define the pattern to search for files ending with "tp.csv"
    pattern = os.path.join(directory, pattern)
    
    # Use glob to find all matching files
    matching_files = glob.glob(pattern)
    
    return matching_files

def extract_last_column_from_matching_lines(csv_file_path, attributes, float_flag):
    matching_lines_last_columns = []
    CHECK_PWR = True
    VAL_INDEX = -1
    with open(csv_file_path, mode='r', newline='') as csvfile:
        csvreader = csv.reader(csvfile)
        
        for row in csvreader:
            if CHECK_PWR:
                if len(row) > 8: # pwr was ran, more # of columns
                    VAL_INDEX = 6
                    CHECK_PWR = False
            row_str = ','.join(row)  # Join the row into a single string for easier checking
            for attr in attributes: 
                if attr in row_str:
                    if row:  # Ensure the row is not empty
                        if float_flag:  # number is a float 
                          last_column_value = "{} = {:.2f}".format(attr,float(row[VAL_INDEX]))
                        else : 
                          last_column_value = "{} = {:}".format(attr,int(row[VAL_INDEX]))
                        matching_lines_last_columns.append(last_column_value)
            #if "sequential,128,1" in row_str or "random,512,8" in row_str:
            #    if row:  # Ensure the row is not empty
            #        last_column_value = row[-1]
            #        matching_lines_last_columns.append(last_column_value)
    return matching_lines_last_columns


def check_zero_size_files(directory):
    zero_size_files = []

    # List all files in the directory
    for filename in os.listdir(directory):
        file_path = os.path.join(directory, filename)

        # Check if it's a file (not a directory)
        if os.path.isfile(file_path):
            # Check if the file size is zero
            if os.path.getsize(file_path) == 0:
                zero_size_files.append(filename)

    return zero_size_files

def check_file_sizes(expected_sizes):
    actual_sizes = {}
    status = {}

    for file_name, expected_size in expected_sizes.items():
        file_path = file_name
        if os.path.exists(file_path):
            actual_size = os.path.getsize(file_path)
            actual_sizes[file_name] = actual_size
            if actual_size >= expected_size:
                status[file_name] = "OK"
            else:
                status[file_name] = f"found {actual_size} bytes only"

        else:
            actual_sizes[file_name] = "Not Found"
            status[file_name] = "Not Found"

    return actual_sizes, status

def find_output_in_subdirectories(directory):
    # Walk through the directory tree
    for root, dirs, files in os.walk(directory):
        # Check for 'output' in directories
        for dir_name in dirs:
            if dir_name == "output":
                full_path = os.path.join(root, dir_name)
                return(full_path)
        
        # Check for 'output' in files
        for file_name in files:
            if file_name == "output":
                full_path = os.path.join(root, file_name)
                return(full_path)


def main(top_directory):


    hostname = exec_cmd("hostname")[0].strip()

    #full_path=find_output_in_subdirectories(top_directory)
    full_path=top_directory
    #print(full_path)

    zero_size_files = check_zero_size_files(full_path)

    status_msg = hostname + "\n" + str(date.today()) + ':' + full_path + '\n'
    if zero_size_files:
        warning_msg = (
            f"  Warning: Found {len(zero_size_files)} file(s) with zero size \n    = "
            + "\n".join(zero_size_files)
        )
        status_msg = status_msg + warning_msg

    #Find the throughput file name to extract primary metric numbers
    matching_files = find_files_ending_with_pattern(full_path, "*GB_tp.csv")

    if matching_files:
        for file in matching_files:
            last_columns = extract_last_column_from_matching_lines(file, PRIMARY_METRICS, True) #True means floating number with prec=2

            # Regular expression to find numbers following the '=' sign
            extracted_numbers = []
            for line in last_columns:
                pattern = re.compile(r'=\s*([\d.]+)')
                matches = pattern.findall(line)
                if matches:
                    extracted_numbers.extend(matches)


            status_msg = status_msg + '\n  5-primary metrics\' consistency'
            status_msg = status_msg + '\n    = ' + str(extracted_numbers) + "\n"
            

    else:

        status_msg = status_msg + '\n  No t-put file found.'

    matching_files = find_files_ending_with_pattern(full_path, "*logpage_tp.csv")
    if matching_files:
        for file in matching_files:
            last_columns = extract_last_column_from_matching_lines(file, LOGPAGE_ATTR, False) #True means integer number

            # Regular expression to find numbers following the '=' sign
            extracted_numbers = []
            for line in last_columns:
                pattern = re.compile(r'=\s*([\d.]+)')
                matches = pattern.findall(line)
                if matches:
                    extracted_numbers.extend(matches)


            status_msg = status_msg + '\n  Log Page Attr:' + '[ Warning CTT, TMT1 TC, TMT2 TC, DA HRR ]'
            status_msg = status_msg + '\n               = ' + str(extracted_numbers) + "\n"
            

    else:

        status_msg = status_msg + 'No log page found.'





    lspci_matching_files = find_files_ending_with_pattern(full_path, "*lspci.txt")
    presence=0
    if lspci_matching_files:
        for file in lspci_matching_files:
            lnk_status = print_lnksta_lines(file)
            if presence==0:
               status_msg = status_msg + "\n  PCIe before >> " + lnk_status
               presence = 1
            else :
               status_msg = status_msg + "         after  >> " + lnk_status
    else:
        status_msg += 'No lspci file found.'


    email_body = status_msg
    with open("status_msg.txt", 'w') as f:
        f.write(email_body)

    cmd = "scp {} sysint@{}:/home/sysint/Desktop/status_msg.tmp".format("status_msg.txt", MASTER_SERVER)
    exec_cmd(cmd)
    cmd = "ssh sysint@{} '{}'".format(MASTER_SERVER,'cat /home/sysint/Desktop/status_msg.tmp >> /home/sysint/Desktop/status_msg.txt')
    exec_cmd(cmd)
    cmd = "ssh sysint@{} '{}'".format(MASTER_SERVER,'rm /home/sysint/Desktop/status_msg.tmp')
    exec_cmd(cmd)

    '''
    with open('status_msg.txt', 'r') as file:
        content = file.read()
        print(content)
    '''
    
    

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Check for DTF_Results in a directory.")
    parser.add_argument('top_directory', help='The directory to check the status')

    args = parser.parse_args()

    main(args.top_directory)

