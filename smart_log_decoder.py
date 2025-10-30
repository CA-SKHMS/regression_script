
import glob, sys

def combine_hex(list):
    unite = ""
    for val in list:
        unite += val
    return unite

def reverse(content_list):
    hex_vals = []

    # Loop goes through content list and only places necessary hex vals into list
    for val in content_list:
        if ':' not in val:
            hex_vals.append(val)

    # While loop to remove any empty strings
    while('' in hex_vals):
        hex_vals.remove('')

    #print(hex_vals)

    # The code below is meant to read each line of the text backwards and combine the hex vals into one value
    temp_1 = []
    temp_2 = []
    count = 0
    order_hex = []

    for hex in hex_vals:
        temp_1.append(hex)

        if count == 15:
            for i in reversed(temp_1):
                temp_2.append(i)
            order_hex.append(combine_hex(temp_2))

            # Reset temp lists and count for next line
            temp_1.clear()
            temp_2.clear()
            count = 0

        else:
            count += 1

#    print(order_hex)
    raw = int(order_hex[0].lstrip('0'), 16)
    return raw
# -------------------------------------------------------------------------------------

# Open raw log file
for fn in glob.glob(sys.argv[1]):
    file = open(fn, "r")

# Read the file content and split elements by space into array
    content = file.read().splitlines()
    rawnand = content[2].split(" ")
    hostbyte = content[3].split(" ")

    print (fn,"\t","RawNAND\t",reverse(rawnand))
    print (fn,"\t","HostBytes\t",reverse(hostbyte))
    file.closed



