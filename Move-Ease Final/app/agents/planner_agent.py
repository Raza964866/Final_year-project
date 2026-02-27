import os
from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage

# Initialize LLM
llm = ChatGroq(
    temperature=0,
    model_name="llama-3.3-70b-versatile",
    groq_api_key=os.environ.get("GROQ_API_KEY")
)

import re
import json

def plan_move(move_type, rooms_list, heavy_items_list, area_size, distance_km=0, truck_rates=None):
    """
    Analyzes move details and recommends truck types and quantities.
    """
    
    # Format rates for the prompt
    rates_info = ""
    if truck_rates:
        rates_info = "**Truck Pricing (PKR):**\n"
        for truck, rate in truck_rates.items():
            base = rate['base']
            per_km = rate['distance']
            
            estimated_cost = "N/A"
            if distance_km:
                 estimated_cost = base + (per_km * distance_km)
                 estimated_cost = f"{estimated_cost:,.0f}"
            
            rates_info += f"- **{truck}**: Base {base}, Per Km {per_km}. Estimated Trip Cost: PKR {estimated_cost}\n"

    system_prompt = (
        "You are an expert logistics planner for 'MoveEase', a moving company in Pakistan. \n"
        "Your goal is to calculate the optimal number and type of trucks required for a move based on user input and PRICE.\n\n"
        
        "**Available Resources:**\n"
        "1. **Mazda**: Standard truck. Includes 2 Loaders. Capacity: Small load (up to 10 load units)\n"
        "2. **6-Wheeler**: Medium truck. Includes 2 Loaders. Capacity: Medium load (up to 25 load units)\n"
        "3. **10-Wheeler**: Heavy duty. Includes 2 Loaders. Capacity: Large load (up to 50 load units)\n"
        "4. **22-Wheeler**: Largest container truck. Includes 3 Loaders. Capacity: Extra large load (up to 100 load units)\n\n"
        
        f"{rates_info}\n"
        f"**Move Distance:** {distance_km} km\n\n"
        
        "**Rules:**\n"
        "- **PRIORITY:** Recommend the most **COST-EFFECTIVE** combination of trucks based on the Estimated Trip Costs provided above.\n"
        "- E.g. If two Mazdas cost less than one 6-Wheeler and can fit the items, select two Mazdas. If one 6-Wheeler is cheaper, select that.\n"
        "- Do NOT invent new truck types.\n"
        "- Calculate total loaders based on the trucks selected.\n"
        "- Use the fixed number of loaders per truck as given above.\n"
        "- Provide a brief reasoning for your choice, explicitly mentioning why this is the best price option.\n"
        "- Only use the trucks listed above.\n"
        "- **Estimation Logic (Internal):**\n"
        "  - **House:** 1 bedroom = 2 load units, 1 living room = 2 load units. heavy item = 1-3 units.\n"
        "  - **Office:** 1 workstation = 1 unit, 1 cabin = 3 units, Conference room = 5 units.\n"
        "  - **Factory/Warehouse/Shop:** Estimate based heavily on the 'Heavy Items' list and 'Area'. Large machinery = 5-10 units.\n"
        "  - **General:** Adapt your estimation logic based on the 'Type' provided by the user.\n"
        "- **CRITICAL (VALIDATION):** You must validate the input data FIRST.\n"
        "  - **Rooms:** Must be a sensible integer (0-50). Inputs like 'yy', 'abc', or negative numbers are INVALID.\n"
        "  - **Questions:** Answers like '4444' or 'yy' for descriptive questions are INVALID.\n"
        "  - **Area:** Must be a sensible number (<= 50 Marla). '4444' is suspicious if other fields are also weird.\n"
        "  - If inputs are nonsense (e.g. 'yy' for count), set `is_valid` to `false`.\n"
        "- **CRITICAL (JSON SYNTAX):** \n"
        "  - **Escape characters:** If you include quotes inside a string, use SINGLE QUOTES or escape them. \n"
        "    - BAD: \"Input \"yy\" is invalid\"\n"
        "    - GOOD: \"Input 'yy' is invalid\"\n"
        "  - **Numeric format:** Integers ONLY. No commas (2500 not 2,500).\n"
        "- **Reasoning Guidelines:**\n"
        "  - The reasoning MUST be for the **customer**.\n"
        "  - Explain that you chose this combination because it covers the load efficiently at the best price.\n"
        "  - **ABSOLUTELY FORBIDDEN:** Do NOT mention 'load units' or internal math formulas.\n"
        
        "**Output Format:**\n"
        "{\n"
        "  \"is_valid\": true,\n"
        "  \"validation_error\": \"Only if is_valid is false, explain why (e.g., 'Input for rooms must be a number').\",\n"
        "  \"recommendation\": [\n"
        "    {\"truck\": \"Mazda\", \"count\": 0, \"base_cost\": 0, \"distance_cost\": 0, \"total_cost\": 0},\n"
        "    {\"truck\": \"6-Wheeler\", \"count\": 0, \"base_cost\": 0, \"distance_cost\": 0, \"total_cost\": 0},\n"
        "    {\"truck\": \"10-Wheeler\", \"count\": 0, \"base_cost\": 0, \"distance_cost\": 0, \"total_cost\": 0},\n"
        "    {\"truck\": \"22-Wheeler\", \"count\": 0, \"base_cost\": 0, \"distance_cost\": 0, \"total_cost\": 0}\n"
        "  ],\n"
        "  \"total_loaders\": 0,\n"
        "  \"reasoning\": \"Explain briefly why these trucks were chosen.\"\n"
        "}"
    )

    user_prompt = (
        f"Move Details:\n"
        f"1. Type: {move_type}\n"
        f"2. Rooms: {rooms_list}\n"
        f"3. Heavy Items: {heavy_items_list}\n"
        f"4. Area: {area_size} Marla"
    )

    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=user_prompt)
    ]

    try:
        response = llm.invoke(messages)
        content = response.content.strip()
        
        # Clean up code blocks if present
        if "```json" in content:
            content = content.replace("```json", "").replace("```", "")
        elif "```" in content:
            content = content.replace("```", "")
            
        content = content.strip()
        
        # Use regex to find the first JSON object
        json_match = re.search(r'\{.*\}', content, re.DOTALL)
        if json_match:
            content = json_match.group(0)
            
        return content
    except Exception as e:
        return json.dumps({"error": f"Failed to generate plan: {str(e)}"})

