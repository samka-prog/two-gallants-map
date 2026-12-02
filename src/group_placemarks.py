import xml.etree.ElementTree as ET
from collections import defaultdict
import os

def group_placemarks_by_story(kml_path):
    if not os.path.exists(kml_path):
        print(f"Error: File not found at {kml_path}")
        return

    # KML files often use namespaces. We define the namespace dictionary.
    namespaces = {
        'kml': 'http://www.opengis.net/kml/2.2'
    }

    try:
        tree = ET.parse(kml_path)
        root = tree.getroot()
    except Exception as e:
        print(f"Error parsing KML XML file: {e}")
        return

    # Find all Placemark elements.
    # KML elements are usually prefixed with the namespace.
    placemarks = root.findall('.//kml:Placemark', namespaces)
    if not placemarks:
        # Fallback in case namespace is not registered in the standard way
        # or elements are prefix-less
        placemarks = root.findall('.//Placemark')

    def find_elem(parent, tag):
        # Helper to find elements with or without namespace prefix
        elem = parent.find(f'kml:{tag}', namespaces)
        if elem is None:
            elem = parent.find(tag)
        return elem

    def find_all_elems(parent, tag):
        # Helper to find all elements with or without namespace prefix
        elems = parent.findall(f'kml:{tag}', namespaces)
        if not elems:
            elems = parent.findall(tag)
        return elems

    grouped_data = defaultdict(list)

    for placemark in placemarks:
        # Get the name of the placemark
        name_elem = find_elem(placemark, 'name')
        name = name_elem.text.strip() if name_elem is not None and name_elem.text else "Unnamed Placemark"

        story = None

        # Method 1: Extract from ExtendedData -> Data name="story" -> value
        extended_data = find_elem(placemark, 'ExtendedData')
        if extended_data is not None:
            # Look for <Data name="story">
            data_elements = find_all_elems(extended_data, 'Data')
            for data in data_elements:
                if data.attrib.get('name') == 'story':
                    value_elem = find_elem(data, 'value')
                    if value_elem is not None and value_elem.text:
                        story = value_elem.text.strip().strip('"')
                        break

        # Method 2 fallback: Extract from description if story wasn't found in ExtendedData
        if not story:
            desc_elem = find_elem(placemark, 'description')
            if desc_elem is not None and desc_elem.text:
                desc_text = desc_elem.text
                # Try to parse 'story: "Story Name"' from CDATA/description
                if 'story:' in desc_text:
                    try:
                        # Extract the part after 'story:' and grab the text between quotes
                        story_part = desc_text.split('story:')[1].split('<br>')[0].split('\n')[0].strip()
                        if '"' in story_part:
                            story = story_part.split('"')[1]
                        else:
                            story = story_part
                    except Exception:
                        pass

        # Use fallback if still no story found
        if not story:
            story = "Unknown Story"
        else:
            # Clean and normalize story title by stripping straight and curly quotes
            story = story.strip().strip('"').strip('“').strip('”').strip("'")

        # Extract coordinates if available
        coords = "No coordinates"
        point = find_elem(placemark, 'Point')
        if point is not None:
            coords_elem = find_elem(point, 'coordinates')
            if coords_elem is not None and coords_elem.text:
                coords = coords_elem.text.strip()
        else:
            # Fallback for LineString or other geometry types
            line_string = find_elem(placemark, 'LineString')
            if line_string is not None:
                coords_elem = find_elem(line_string, 'coordinates')
                if coords_elem is not None and coords_elem.text:
                    # LineString can have many coordinate points, let's clean it up
                    coords = "LineString: " + "; ".join([pt.strip() for pt in coords_elem.text.strip().split('\n') if pt.strip()])

        grouped_data[story].append({
            'name': name,
            'coordinates': coords
        })

    return grouped_data

def reorganize_kml_by_story(input_path, output_path):
    if not os.path.exists(input_path):
        print(f"Error: File not found at {input_path}")
        return

    namespaces = {
        'kml': 'http://www.opengis.net/kml/2.2'
    }
    
    # Register the namespace globally so ElementTree writes it as the default namespace without prefixes
    ET.register_namespace('', 'http://www.opengis.net/kml/2.2')

    try:
        tree = ET.parse(input_path)
        root = tree.getroot()
    except Exception as e:
        print(f"Error parsing KML XML file: {e}")
        return

    # Find the Document element
    document_elem = root.find('.//kml:Document', namespaces)
    if document_elem is None:
        document_elem = root.find('.//Document')
    
    if document_elem is None:
        print("Error: Could not find <Document> element in the KML file.")
        return

    def find_elem(parent, tag):
        elem = parent.find(f'kml:{tag}', namespaces)
        if elem is None:
            elem = parent.find(tag)
        return elem

    def find_all_elems(parent, tag):
        elems = parent.findall(f'kml:{tag}', namespaces)
        if not elems:
            elems = parent.findall(tag)
        return elems

    # 1. Collect all placemarks and group them by story (storing XML elements)
    story_to_placemarks = defaultdict(list)
    placemarks = root.findall('.//kml:Placemark', namespaces) or root.findall('.//Placemark')
    
    for placemark in placemarks:
        story = None
        extended_data = find_elem(placemark, 'ExtendedData')
        if extended_data is not None:
            data_elements = find_all_elems(extended_data, 'Data')
            for data in data_elements:
                if data.attrib.get('name') == 'story':
                    value_elem = find_elem(data, 'value')
                    if value_elem is not None and value_elem.text:
                        story = value_elem.text.strip()
                        break

        if not story:
            desc_elem = find_elem(placemark, 'description')
            if desc_elem is not None and desc_elem.text:
                desc_text = desc_elem.text
                if 'story:' in desc_text:
                    try:
                        story_part = desc_text.split('story:')[1].split('<br>')[0].split('\n')[0].strip()
                        if '"' in story_part:
                            story = story_part.split('"')[1]
                        else:
                            story = story_part
                    except Exception:
                        pass

        if not story:
            story = "Unknown Story"
        else:
            story = story.strip().strip('"').strip('“').strip('”').strip("'")

        story_to_placemarks[story].append(placemark)

    # 2. Remove all existing Folder and direct Placemark elements under Document
    folders = document_elem.findall('.//kml:Folder', namespaces) or document_elem.findall('.//Folder')
    for folder in folders:
        for parent in root.iter():
            if folder in parent:
                parent.remove(folder)

    direct_placemarks = document_elem.findall('kml:Placemark', namespaces) or document_elem.findall('Placemark')
    for placemark in direct_placemarks:
        document_elem.remove(placemark)

    # 3. Create a new Folder for each story and append their respective Placemarks
    ns_prefix = '{http://www.opengis.net/kml/2.2}'
    for story in sorted(story_to_placemarks.keys()):
        folder_elem = ET.Element(f'{ns_prefix}Folder')
        name_elem = ET.SubElement(folder_elem, f'{ns_prefix}name')
        name_elem.text = story
        
        for placemark in story_to_placemarks[story]:
            folder_elem.append(placemark)
            
        document_elem.append(folder_elem)

    # Write out the reorganized KML file
    try:
        tree.write(output_path, encoding='utf-8', xml_declaration=True)
        print(f"Successfully generated new grouped KML file: {output_path}")
    except Exception as e:
        print(f"Error saving new KML file: {e}")

if __name__ == '__main__':
    kml_file_path = "data/raw/Mapping_Dubliners_Project_ by_Jasmine_Mulliken_PhD.kml"
    output_kml_path = "data/processed/Mapping_Dubliners_Project_Grouped.kml"  # never overwrite data/raw
    
    print(f"Parsing and grouping placemarks from '{kml_file_path}'...\n")
    grouped = group_placemarks_by_story(kml_file_path)
    
    if grouped:
        total_placemarks = sum(len(items) for items in grouped.values())
        print(f"Total stories identified: {len(grouped)}")
        print(f"Total placemarks grouped: {total_placemarks}\n")
        print("=" * 60)
        
        # Sort stories alphabetically for display
        for story in sorted(grouped.keys()):
            items = grouped[story]
            print(f"Story: \"{story}\" ({len(items)} placemarks)")
        
        print("\nReorganizing and generating new KML file...")
        reorganize_kml_by_story(kml_file_path, output_kml_path)
