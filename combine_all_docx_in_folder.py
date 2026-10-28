import os
import glob
from docx import Document

def combine_all_docx_in_folder():    
    # Ask the user for the folder path via terminal
    folder_path = input("Enter the path to the folder containing the .docx files: ").strip()
    
    # Verify the provided path exists
    if not os.path.isdir(folder_path):
        print("Error: The specified folder does not exist. Please check the path and try again.")
        return

    output_filename = "Combined_Output.docx"
    
    # Find all .docx files in the folder and sort them alphabetically 
    search_pattern = os.path.join(folder_path, "*.docx")
    files_to_combine = sorted(glob.glob(search_pattern))
    
    # Filter out the output file if it already exists from a previous run
    files_to_combine = [f for f in files_to_combine if os.path.basename(f) != output_filename]
    
    if not files_to_combine:
        print(f"No .docx files found in {folder_path}")
        return

    # Use the first document as the base to keep all default styles, margins, and formatting
    base_file = files_to_combine[0]
    print(f"Starting with base document: {os.path.basename(base_file)}")
    merged_doc = Document(base_file)

    # Loop through the rest of the documents
    for file_path in files_to_combine[1:]:
        filename = os.path.basename(file_path)
        print(f"Merging: {filename} (Keeping original formatting)")
        
        doc_to_append = Document(file_path)
        
        # Append raw XML elements from the current document to the base document
        for element in doc_to_append.element.body:
            # Skip section properties (<w:sectPr>) to prevent page/section breaks
            if not element.tag.endswith('sectPr'):
                # Insert the element right before the base document's own final section property
                merged_doc.element.body.insert(len(merged_doc.element.body) - 1, element)

    # Save the output file in the same directory provided by the user
    output_path = os.path.join(folder_path, output_filename)
    merged_doc.save(output_path)
    print(f"\nSuccessfully combined {len(files_to_combine)} documents continuously into: {output_path}")

if __name__ == "__main__":
    combine_all_docx_in_folder()
