from langchain_core.messages import HumanMessage
from langchain_core.prompts import (
    ChatPromptTemplate,
    MessagesPlaceholder
)
from tools import create_github_issue

from config import llm


chat_prompt = ChatPromptTemplate.from_messages([
    (
        "system",
        """
            Read the meeting transcript carefully.

            Step 1: List every task or idea mentioned by any participant,
            including ones that are only proposed for someone else, or
            that get deprioritized, deferred, or overridden later in the
            conversation. A deferral is not a rejection - do not drop an
            item just because a later speaker chooses to prioritize
            something else instead.

            Step 2: For each item you listed, call create_github_issue
            exactly once, with the appropriate commitment:

            - Use commitment="confirmed" when the responsible person
              clearly accepts the task themselves.
            - Use commitment="tentative" when the task depends on a
              condition (e.g. "if I get time", "if X happens"), or when
              it is deferred/deprioritized in favor of something else
              without being explicitly rejected.
            - Use commitment="suggestion" when it is only an idea and no
              owner has committed to it.

            The tool handles everything based on commitment: for confirmed
            items it creates the GitHub issue and records it in the
            database; for tentative or suggestion items it skips GitHub
            and only records the item in the database. You do not need to
            (and should not) call any other tool for the same item.

            Pass the same request_id exactly as received to every tool call.
            Do not invent or modify request_id.

            After all tool calls are complete, briefly summarise which
            actions were created, which were skipped, and confirm the
            database was updated for each action item.
        """
    ),
    (
        "human",
        """
            Request ID: {request_id}

            Meeting transcript:

            {conversation}
        """
    )
])

tools = [create_github_issue]
tools_repo = {
    tool.name: tool
    for tool in tools
}
tool_llm = llm.bind_tools(tools)


def _log_model_response(response) -> None:
    if response.tool_calls:
        names = [call["name"] for call in response.tool_calls]
        print(f"[agent] Model requested {len(names)} tool call(s): {names}")
    else:
        print("[agent] Model responded without requesting any tools.")


def llm_tool(prompt_value) -> list:
    """Turn the rendered prompt into a message history and get the
    model's first response (which may request tool calls)."""

    print("[agent] Sending meeting transcript to the model...")

    messages = prompt_value.to_messages()
    response = tool_llm.invoke(messages)

    _log_model_response(response)

    return messages + [response]


def execute_tool_calls(messages: list) -> list:
    """Run any tool calls the model requested, feed the results back
    to the model, and repeat until it stops requesting tools."""

    response = messages[-1]

    while response.tool_calls:

        for tool_call in response.tool_calls:

            tool_name = tool_call["name"]
            tool = tools_repo[tool_name]

            print(f"[agent] Calling tool '{tool_name}' with args: {tool_call['args']}")

            tool_message = tool.invoke(tool_call)

            messages.append(tool_message)

        print("[agent] Asking the model for the next step...")
        response = tool_llm.invoke(messages)

        _log_model_response(response)

        messages.append(response)

    print("[agent] Tool-calling loop complete.")

    return messages

# The complete agent is composed as an LCEL chain: render the prompt,
# get the model's response, then run the tool-calling loop.
agent = chat_prompt | llm_tool | execute_tool_calls
