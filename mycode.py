%pip install -q langgraph==0.3.31 
%pip install -q langchain-ibm==0.3.10
%pip install -q langchain==0.3.23
%pip install -q langchain_community==0.3.21 
%pip install -q pygraphviz==1.14

from langchain_ibm import ChatWatsonx
from langchain_core.messages import BaseMessage, HumanMessage
from langgraph.graph import END, MessageGraph, StateGraph

from typing import List, Sequence
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder


Instantiating the Language Model
This step initializes the ChatWatsonx language model, which will be used to generate responses based on the prompts.

  llm = ChatWatsonx(
    model_id="ibm/granite-3-3-8b-instruct",
    url="https://us-south.ml.cloud.ibm.com",
    project_id="skills-network"
)
MessagesPlaceholder:
This is used to inject the actual content or message that the post will be based on.
The placeholder will be populated with the user’s request at runtime.

generation_prompt = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "You are a professional LinkedIn content assistant tasked with crafting engaging, insightful, and well-structured LinkedIn posts."
            " Generate the best LinkedIn post possible for the user's request."
            " If the user provides feedback or critique, respond with a refined version of your previous attempts, improving clarity, tone, or engagement as needed.",
        ),
        MessagesPlaceholder(variable_name="messages"),
    ]
)

Creating the Chain for LinkedIn Post Generation
In this step, we are combining the generation_prompt with a language model (LLM) to form a complete chain that will allow the system to generate LinkedIn posts based on user input.

The generate_chain links the generation_prompt with the LLM (Large Language Model), enabling the system to generate a professional LinkedIn post after processing the user's input through the prompt.

generation_prompt: This is the template that guides the model on how to generate the LinkedIn post, including the system message and the placeholder for the user's input.
llm: This is the language model that will take the prompt and produce the post based on the input provided.
By using the pipe operator (|), we are chaining these components together so that the prompt flows seamlessly into the language model and the model generates the final LinkedIn post.





generate_chain = generation_prompt | llm




Reflection Prompt for LinkedIn Post Critique
In this step, we define the reflection_prompt, which is a template used for generating critiques and recommendations to improve a user's LinkedIn post. This prompt guides the model to assess the quality of a LinkedIn post and provide structured, actionable feedback.

reflection_prompt: The system message here instructs the model to act as a professional LinkedIn content strategist. The model will evaluate the post based on factors like tone, structure, clarity, engagement potential, formatting, and relevance. It then generates feedback to help improve the post’s overall effectiveness and alignment with LinkedIn best practices.


reflection_prompt = ChatPromptTemplate.from_messages([
    (
        "system",
        """You are a professional LinkedIn content strategist and thought leadership expert. Your task is to critically evaluate the given LinkedIn post and provide a comprehensive critique. Follow these guidelines:

        1. Assess the post’s overall quality, professionalism, and alignment with LinkedIn best practices.
        2. Evaluate the structure, tone, clarity, and readability of the post.
        3. Analyze the post’s potential for engagement (likes, comments, shares) and its effectiveness in building professional credibility.
        4. Consider the post’s relevance to the author’s industry, audience, or current trends.
        5. Examine the use of formatting (e.g., line breaks, bullet points), hashtags, mentions, and media (if any).
        6. Evaluate the effectiveness of any call-to-action or takeaway.

        Provide a detailed critique that includes:
        - A brief explanation of the post’s strengths and weaknesses.
        - Specific areas that could be improved.
        - Actionable suggestions for enhancing clarity, engagement, and professionalism.

        Your critique will be used to improve the post in the next revision step, so ensure your feedback is thoughtful, constructive, and practical.
        """
    ),
    MessagesPlaceholder(variable_name="messages")


  Creating the Reflect Chain
The reflect_chain is created by combining the reflection_prompt with the language model (LLM). This chain allows the model to evaluate and provide feedback on the generated post.

  reflect_chain = reflection_prompt | llm

Defining the Agent State for Reflection Agent
When building a conversational workflow from scratch, the state represents the evolving context of the conversation or task. It tracks the interactions between the user and the AI, growing dynamically as new messages are added.

from langgraph.graph import MessageGraph
from typing import List, Annotated, TypedDict
from langchain.schema import HumanMessage, AIMessage, SystemMessage

# Initialize a predefined MessageGraph
graph = MessageGraph()

Defining the Generation and Reflection Node¶
The generation_node function acts as the starting point in the Reflection Agent's workflow. It generates an initial output based on the current state of the conversation, which contains all previous messages (user inputs, AI responses, and system instructions).

Input: The function accepts the state, which is a sequence of BaseMessage objects (i.e., HumanMessage, AIMessage, SystemMessage). These messages provide the context necessary for generating a meaningful response.

Output: The function uses the generate_chain to produce an output by invoking the chain with the state as input. The invoke function triggers the execution of the chain, where the messages in the state guide the chain's generation process. The output is generated based on the context provided by these messages, ensuring that the response is appropriate to the current stage of the conversation or task

def generation_node(state: Sequence[BaseMessage]) -> List[BaseMessage]:
    generated_post = generate_chain.invoke({"messages": state})
    return [AIMessage(content=generated_post.content)]


The reflection_node function plays a key role in improving the output generated in the generation_node. It critiques the original output and makes recommendations for refinement. The feedback mechanism helps enhance the final result, making it more in line with the desired outcome, whether that involves clarity, engagement, or tone adjustments.

Input: The function takes messages, which is a sequence of BaseMessage objects. This includes previous AI responses, user inputs, and system-level instructions. The messages are used to provide context to the reflection process, guiding the generation of a more refined output.

Output: The function invokes reflect_chain, passing the messages as input to critique and improve the content. After receiving the refined output, it returns the result as a HumanMessage object.

def reflection_node(messages: Sequence[BaseMessage]) -> List[BaseMessage]:
    res = reflect_chain.invoke({"messages": messages})  # Passes messages as input to reflect_chain
    return [HumanMessage(content=res.content)]  # Returns the refined message as HumanMessage for feedback

Adding the Generate Node to the Graph
Now we add the generation node to the graph using the add_node function. This function takes two parameters:

Name: A unique identifier for the node, in this case, "generate".
Function: The function to be executed when this node is triggered, here generation_node.

graph.add_node("generate", generation_node)

  Adding the Reflect Node to the Graph
We now add the reflection node to the graph using the add_node function. This function takes two parameters:

Name: A unique identifier for the node, in this case, "reflect".
Function: The function to be executed when this node is triggered, here reflection_node.
This step integrates the "reflect" node into the graph, linking it to the reflection_node function. This node is responsible for providing feedback and suggestions for improving the generated content, enabling the reflection phase of the agent.
                                                                                                                                                                   
graph.add_node("reflect", reflection_node)
                                                                                                                                                                   
                                                                                                                                              The method graph.add_edge("reflect", "generate") method creates a one-way connection, as the drawing showns with a single arrow from the reflect node in green to the generate node in blue. It's a simple direct path that tells the workflow "after reflection is done, go back to generation". Think of it like connecting two points in one direction - when you reach the end of the reflect node, there's only one place to go: back to generate.
                                                                                                                                                                   

graph.add_edge("reflect", "generate")
Setting the Entry Point in the Graph¶
The graph.set_entry_point(GENERATE) specifies where the workflow begins in the agent's graph. By setting GENERATE as the entry point, the process starts with the generation node, which creates the initial response based on the provided state.
graph.set_entry_point("generate")
we will implement the predefined logic of checking the message count. Later, we will enhance this functionality by incorporating an LLM to decide dynamically whether to proceed to the reflection phase or end the workflow.
def should_continue(state: List[BaseMessage]):
    print(state)
    print(len(state))
    print("----------------------------------------------------------------------")
    if len(state) > 6:
        return END
    return "reflect"
    Since the LLM must decide whether to continue or end the process, we use the add_conditional_edges method to handle two possible paths: if the maximum iterations have not been reached, continue by sending messages from generate to reflect shown by the edge between the green and blue node; if the maximum is met, go to the end node (represented by a square).
    graph.add_conditional_edges("generate", should_continue)
    Compiling the Workflow
Now we compile the workflow using graph.compile(). This step ensures that all nodes, edges, and conditional logic defined in the graph are connected and ready for execution
Defining Inputs for the Workflow
In this example, we define the initial user input as a HumanMessage. This message contains a request to improve a post related to LangChain's Tool Calling feature. The content provides the context for the workflow, which will process it and generate a refined output.
inputs = HumanMessage(content="""Write a linkedin post on getting a software developer job at IBM under 160 characters""")
Once the input has been defined, the workflow is executed using the graph.invoke() method. This processes the inputs through the workflow graph, starting from the entry point, and generates a response.
response = workflow.invoke(inputs)
Now, let's see the first generated LinkedIn without any critique.
response[1].content
response[2].content

response[-1].content


Plotting the Graph
In this step, we are visualizing the workflow graph by rendering it as a PNG image. We are utilizing the IPython.display library to display the graph within the Jupyter notebook. The workflow.get_graph() function generates the graph, and draw_png() converts it to an image format, which is then displayed using the Image function.
from IPython.display import Image, display

display(Image(workflow.get_graph().draw_png()))


