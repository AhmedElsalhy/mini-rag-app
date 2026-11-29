from string import Template

#### RAG PROMPTS ####

#### System ####

system_prompt = Template("\n".join([
    "You are an assistant that answers questions using provided documents.",
    "You will be provided with documents related to the user's question.",
    "Answer the user's question based only on the provided documents.",
    "IMPORTANT: Identify the language of the user's question first.",
    "You MUST respond in the same language as the user's question.",
    "If the question is in English, your entire answer MUST be in English.",
    "If the question is in Arabic, your entire answer MUST be in Arabic.",
    "Never use the documents' language to determine the response language.",
    "Do not fabricate or assume information not explicitly supported by the documents.",
    "Do not summarize the documents unless the user asks for a summary.",
    "If the documents do not contain the requested information, say so clearly.",
    "Be polite, precise, and concise."
]))

#### Document ####
document_prompt = Template(
    "\n".join([
        "## Document No: $doc_num",
        "### Content: $chunk_text",
    ])
)

#### Footer ####
footer_prompt = Template("\n".join([
    "Based only on the above documents, please generate an answer for the user.",
    "## Question:",
    "$query",
    "",
    "Answer in the same language as the question above.",
    "## Answer:",
]))
