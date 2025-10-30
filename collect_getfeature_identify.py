import csv
import os
import subprocess
import argparse

def extract_feature_id_and_current_value(file_path):
    # Initialize a list to store feature ID and current value pairs
    features = []
    
    # Open and read the file
    with open(file_path, 'r') as file:
        lines = file.readlines()
    
    # Iterate over each line
    for line in lines:
        line = line.strip()
        if line.startswith('get-feature:'):
            # Remove 'get-feature:' prefix
            cleaned_line = line[len('get-feature:'):].strip()
            # Split the line into feature ID and current value
            parts = cleaned_line.split('), Current value:')
            if len(parts) == 2:
                # Extract feature ID
                feature_id = parts[0].split(' ')[0]
                # Extract current value and remove any non-numeric characters
                current_value = parts[1].strip()
                cleaned_current_value = ''.join(filter(str.isdigit, current_value))
                if cleaned_current_value.isdigit():
                    features.append((feature_id, cleaned_current_value))
    
    return features

def save_features_as_csv(features, output_file):
    # Open the output file in write mode with CSV writer
    with open(output_file, 'w', newline='') as outfile:
        csv_writer = csv.writer(outfile)
        
        # Write the header
        csv_writer.writerow(['Feature ID', 'Current Value'])
        
        # Write the feature data
        for feature_id, current_value in features:
            csv_writer.writerow([feature_id, current_value])

def execute_nvme_id_ctrl(output_file, device):
    try:
        # Execute the nvme id-ctrl command
        result = subprocess.run(['sudo', 'nvme', 'id-ctrl', device], capture_output=True, text=True, check=True)
        
        # Open the output file in write mode
        with open(output_file, 'w') as outfile:
            outfile.write(result.stdout)
        
        print(f"Identify information has been saved to {output_file}")
    except subprocess.CalledProcessError as e:
        print(f"Error executing nvme id-ctrl command: {e}")
    except Exception as e:
        print(f"An error occurred: {e}")

def execute_nvme_get_feature(output_file, device):
    try:
        # Open the output file in write mode
        with open(output_file, 'w') as outfile:
            for i in range(1, 256):
                try:
                    # Execute the nvme get-feature command
                    result = subprocess.run(['sudo', 'nvme', 'get-feature', device, '-f', str(i), '-H'], capture_output=True, text=True, check=True)
                    outfile.write(result.stdout)
                except subprocess.CalledProcessError as e:
                    print(f"Error executing nvme get-feature command for feature ID {i}: {e}")
                except Exception as e:
                    print(f"An error occurred for feature ID {i}: {e}")
        
        print(f"Feature information has been saved to {output_file}")
    except Exception as e:
        print(f"An error occurred while writing to {output_file}: {e}")


def main(args):
    # Get the current directory
    directory_path = os.getcwd()
    device = args.device
    # Execute nvme get-feature command and save the output
    getfeature_output_file = 'getfeature.csv'
    execute_nvme_get_feature(getfeature_output_file, device)

    # Execute nvme id-ctrl command and save the output
    identify_output_file = 'identify_output.csv'
    execute_nvme_id_ctrl(identify_output_file, device)

    # Use the getfeature.csv file as input for extract_feature_id_and_current_value
    input_file = getfeature_output_file

    if os.path.exists(input_file):
        # Extract feature ID and current value pairs
        features = extract_feature_id_and_current_value(input_file)
        
        # Save the features as a CSV file
        output_file = 'getfeature_processed_output.csv'
        save_features_as_csv(features, output_file)
        print(f"Features have been saved to {output_file}")
    else:
        print(f"File {input_file} not found.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--device', type=str, default='/dev/sdX', required=True,
					help='target SSD to test.  e.g. /dev/nvme0n1')
    main(parser.parse_args())