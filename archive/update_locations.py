import csv
import os

def main():
    file_path = '/Users/ianasam/Documents/study/project/mapvis/locations_two_gal_add.csv'
    
    if not os.path.exists(file_path):
        print(f"Error: File not found at {file_path}")
        return

    # Read the original CSV
    with open(file_path, mode='r', encoding='utf-8') as f:
        reader = csv.reader(f)
        header = next(reader)
        rows = list(reader)

    # Prepare new header: replace 'Numeration' (index 0) with 'ID_visited' and 'ID_mentioned'
    new_header = ['ID_visited', 'ID_mentioned'] + header[1:]

    new_rows = []
    visited_count = 0
    mentioned_count = 0

    for row in rows:
        if not row:
            continue
        status = row[1].strip()
        
        if status == 'Visited':
            visited_count += 1
            mentioned_count = 0  # reset mentioned index for the new visited location
            id_visited = str(visited_count)
            id_mentioned = ''
        elif status == 'Mentioned':
            id_visited = ''
            mentioned_count += 1
            id_mentioned = f"{visited_count}_{mentioned_count}"
        else:
            id_visited = ''
            id_mentioned = ''
            
        new_row = [id_visited, id_mentioned] + row[1:]
        new_rows.append(new_row)

    # Write back to the same file
    with open(file_path, mode='w', encoding='utf-8', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(new_header)
        writer.writerows(new_rows)
        
    print("Successfully updated CSV file.")

if __name__ == '__main__':
    main()
