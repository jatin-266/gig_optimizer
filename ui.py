import gradio as gr
from crew_config import create_crew
import fitz  # PyMuPDF
import docx
import tempfile

# 🎨 Custom CSS
custom_css = """
body {
    background: linear-gradient(135deg, #240046, #5a189a, #4cc9f0);
    font-family: 'Segoe UI', sans-serif;
}
#main-title h1 {
    text-align: center;
    font-size: 2.5rem;
    color: white;
    padding: 1rem;
    margin-bottom: 20px;
}
.gr-box {
    background-color: #f5f5f5 !important;  /* soft grey */
    border-radius: 16px;
    padding: 20px;
    box-shadow: 0 0 10px rgba(0,0,0,0.1);  /* lighter shadow */
}

button {
    background: linear-gradient(to right, #ff6a00, #ee0979) !important;
    color: white !important;
    border-radius: 10px !important;
    font-weight: bold;
    font-size: 1rem;
}
button:hover {
    transform: scale(1.05);
    transition: 0.3s ease-in-out;
}
.markdown-body h2 {
    color: #3a0ca3;
    font-size: 1.5rem;
    margin-top: 1rem;
}
.markdown-body {
    font-size: 1rem;
    color: #333;
}
"""

# 📄 File reading logic
def extract_text_from_file(file):
    if file is None:
        return ""
    file_name = file.name.lower()

    if file_name.endswith(".txt"):
        try:
            return file.read().decode("utf-8")
        except AttributeError:
            return str(file)

    elif file_name.endswith(".pdf"):
        text = ""
        with fitz.open(stream=file.read(), filetype="pdf") as doc:
            for page in doc:
                text += page.get_text()
        return text

    elif file_name.endswith(".docx"):
        doc = docx.Document(file)
        return "\n".join([para.text for para in doc.paragraphs])

    else:
        return "❌ Unsupported file format."

# 🧠 Format output beautifully
def format_output(raw_text: str) -> str:
    print("📥 Unformatted Text:\n", raw_text)

    markdown_output = ""

    # 🧩 Profile Analysis
    if "List of weaknesses" in raw_text:
        markdown_output += "## 🧩 Profile Analysis\n\n"
        start = raw_text.find("List of weaknesses")
        end = raw_text.find("Final Answer:", start + 10)
        if end == -1:
            end = len(raw_text)
        analysis_text = raw_text[start:end].strip()
        for line in analysis_text.splitlines():
            if line.strip():
                markdown_output += f"- {line.strip()}\n"
        markdown_output += "\n---\n\n"

    # 💡 Niche Suggestions
    if "niche suggestions" in raw_text.lower() or "1." in raw_text:
        markdown_output += "## 💡 Niche Suggestions\n\n"
        lines = raw_text.splitlines()
        for line in lines:
            if any(line.strip().startswith(str(i)+".") for i in range(1, 10)):
                markdown_output += f"{line.strip()}\n"
        markdown_output += "\n---\n\n"

    # 📝 Gig Title & Description
    if "gig title" in raw_text.lower():
        markdown_output += "## 📝 Gig Title & Description\n\n"
        lines = raw_text.splitlines()
        current_title = ""
        description_lines = []
        in_description = False

        for line in lines:
            line_lower = line.lower()
            if "gig title" in line_lower:
                if current_title:
                    markdown_output += f"**🎯 {current_title}**\n\n"
                    if description_lines:
                        markdown_output += "**📄 Description:**\n\n" + "\n".join(description_lines) + "\n\n"
                    description_lines = []
                current_title = line.split(":", 1)[-1].strip()
                in_description = False

            elif "description" in line_lower:
                in_description = True
            elif in_description:
                if line.strip() and "description" not in line.lower():
                    description_lines.append(line.strip())

        # Final write
        if current_title:
            markdown_output += f"**🎯 {current_title}**\n\n"
            if description_lines:
                markdown_output += "**📄 Description:**\n\n" + "\n".join(description_lines) + "\n"

    return markdown_output.strip()



# 🚀 Logic
def optimize_gig(profile_text, profile_file):
    try:
        if profile_file is not None:
            profile_text = extract_text_from_file(profile_file)

        if not profile_text.strip():
            return "❌ Please provide a freelancer profile (paste or upload).", None

        crew = create_crew(profile_text)
        result = crew.kickoff()
        print("🚀 RAW RESULT:", result)
        formatted_result = format_output(str(result))

        # 📝 Cleaned Downloadable Version
        download_text = formatted_result.replace("##", "").replace("**", "").replace("🎯", "Gig Title:").replace("📄", "")


        with tempfile.NamedTemporaryFile(delete=False, mode="w", suffix=".txt", encoding="utf-8") as tmp:
            tmp.write(download_text)
            temp_path = tmp.name

        return formatted_result, temp_path

    except Exception as e:
        return f"❌ Error: {str(e)}", None


# 🌐 Launch UI
def launch_ui():
    with gr.Blocks(css=custom_css, theme=gr.themes.Soft()) as demo:
        gr.Markdown("# 💼 Freelancer Gig Optimizer", elem_id="main-title")

        with gr.Row():
            with gr.Column(scale=1):
                gr.Markdown("### 🔽 Input Your Freelancer Profile")
                profile_input = gr.Textbox(label="📝 Paste Profile (Optional)", placeholder="Paste your freelancer profile here...", lines=12)
                profile_file = gr.File(label="📄 Or Upload File (.txt, .pdf, .docx)", file_types=[".txt", ".pdf", ".docx"])
                submit_btn = gr.Button("🚀 Generate Optimized Gig")

            with gr.Column(scale=1):
                gr.Markdown("### 📋 Output")
                output = gr.Markdown()
                download_link = gr.File(label="📥 Download Result (.txt)")

        submit_btn.click(fn=optimize_gig, inputs=[profile_input, profile_file], outputs=[output, download_link])

    demo.launch()

# 🔁 Launch App
if __name__ == "__main__":
    launch_ui()
