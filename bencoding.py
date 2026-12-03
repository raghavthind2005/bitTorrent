import hashlib


# All helpers return the decoded value and position for next decoding format
# torrent data is in bytes


# From BEP3: Strings are length-prefixed base ten followed by a colon and the string. For example 4:spam 
# corresponds to 'spam'.
# passing whole data so we dont have to preproces how long the format type is
def decode_string(torrent_data, pos):
    # returns string and position for next decoding format
    
    try:
    
        colon_index = torrent_data.find(b':', pos)
    
        length = int(torrent_data[pos:colon_index])
        string_start = colon_index + 1
    
        return torrent_data[string_start:string_start + length], string_start + length 
    
    except ValueError:
        raise ValueError("Invalid string format, decoding string error")    
    
    
# From BEP3: # Integers are represented by an 'i' followed by the number in base 10 followed by an 'e'. 
# For example i3e corresponds to 3 and i-3e corresponds to -3. 

def decode_integer(torrent_data, pos):
    #pos is at i
    try:
        e = torrent_data.find(b'e', pos)
        
        num = int(torrent_data[pos+1:e])
        return num, e + 1 # to avoid e itself
    except ValueError:
        raise ValueError("Invalid integer format, decoding integer error")
    


        
# From BEP3: # Lists are encoded as an 'l' followed by their elements (also bencoded) followed by an 'e'. 
# For example l4:spam4:eggse corresponds to ['spam', 'eggs'].

def decode_list(torrent_data, pos):
    # pos is at l
    try:
        elements = []
        pos += 1
        while chr(torrent_data[pos]) != 'e':
            value, pos = decode_helper(torrent_data, pos)
            elements.append(value)
        return elements, pos + 1 # to avoid e
    
    except ValueError:
        raise ValueError("Invalid list decoding error")
    
# BEP3: Dictionaries are encoded as a 'd' followed by a list of alternating keys and their 
# corresponding values followed by an 'e'. For example, d3:cow3:moo4:spam4:eggse 
# corresponds to {'cow': 'moo', 'spam': 'eggs'} and d4:spaml1:a1:bee corresponds to 
# {'spam': ['a', 'b']}. Keys must be strings and appear in sorted order (sorted as 
# raw strings, not alphanumerics).

def decode_dictionary(torrent_data, pos):
    # pos at d
    try:
        pos += 1
        dictionary = {}
        while chr(torrent_data[pos]) != 'e':
            #Keys must be strings
            key, pos = decode_string(torrent_data, pos)
            value, pos = decode_helper(torrent_data, pos)
            
            dictionary[key] = value
        return dictionary, pos + 1
    except ValueError:
        raise ValueError("Invalid dictionary decoding error")
            
def decode_helper(torrent_data, pos):
    current = chr(torrent_data[pos])
    if current == 'i': # int
        return decode_integer(torrent_data, pos)
    elif current.isdigit(): # str
        return decode_string(torrent_data, pos)
    elif current == 'l': # list
        return decode_list(torrent_data, pos)  
    elif current == 'd':
        return decode_dictionary(torrent_data, pos)
    else:
        raise ValueError("Invalid format")  
    

def decoder(torrent_data):
   # from the spec: metainfo file (the file ending in ".torrent") is a bencoded dictionary
   # so one call is enough
    decoded_data, pos = decode_helper(torrent_data, 0) 
    
    if pos!=len(torrent_data):
        raise ValueError("Error at decode func")
    return decoded_data

def encoder(data):
    #.encode converts to bytes
    if isinstance(data, int):
        return b'i' + str(data).encode() + b'e'
    elif isinstance(data, bytes): # raw 
        return str(len(data)).encode() + b':' + data
        
    elif isinstance(data, list):
        encoded = b'l'
        for item in data:
            encoded += encoder(item)
        encoded += b'e'
        return encoded
    
    elif isinstance(data, dict):
        encoded = b'd'
        for key in sorted(data.keys()): # Keys must be strings and appear in sorted order
            encoded += encoder(key)
            encoded += encoder(data[key])
        encoded += b'e'
        return encoded
    
    else:
        raise ValueError("error at encoder")
    

# From Wiki:

# Inside info dict:

# common fields:
# piece length: number of bytes in each piece (integer)
# pieces: string consisting of the concatenation of all 20-byte SHA1 hash values, one per piece (byte string, i.e. not urlencoded)
# private: (optional) this field is an integer. If it is set to "1", the client MUST publish its presence to get other peers ONLY 
# via the trackers explicitly described in the metainfo file. If this field is set to "0" or is 
# not present, the client may obtain peer from other means, 
# e.g. PEX peer exchange, dht. Here, "private" may be read as "no external peer source".

# For the case of the single-file mode, the info dictionary contains the following structure:

# name: the filename. This is purely advisory. (string)
# length: length of the file in bytes (integer)
# md5sum: (optional) a 32-character hexadecimal string corresponding to the MD5 sum of the file. This is not used by BitTorrent
# at all, but it is included by some programs for greater compatibility.
    
def read_torrent_file(path):
    with open(path, 'rb') as f:
        data  = f.read()
        data = decoder(data)
        
    parent_dict = data[b'info']
    
    info = {}
    info['announce'] = data[b'announce']
    info['piece_length'] = parent_dict[b'piece length']
    info['pieces'] = parent_dict[b'pieces']
    info['name'] = parent_dict[b'name']
    info['length'] = parent_dict[b'length']
    
    #BEP3: info_hash The 20 byte sha1 hash of the bencoded form of the info value from the 
    # metainfo file. This value will almost certainly have to be escaped.
    
    info['info_hash'] = hashlib.sha1(encoder(parent_dict)).digest()
    
    return info