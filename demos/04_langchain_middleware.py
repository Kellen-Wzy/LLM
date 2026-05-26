from langchain.agents.middleware import PIIMiddleWare
''' 
    预定义中间件：
    1.PIIMiddleWare -- 去除隐私中间件
    2.ModelFallBackMiddleWare -- 模型调用重试中间件
    3.HumanInTheLoopMiddleWare -- 人工干预中间件
'''

pii_middleWare_email = PIIMiddleWare(
    "email",
    strateg="redack",
    apply_to_input=False,
    apply_to_output=True
)

pii_middleWare_phont = PIIMiddleWare(
    "phone_number",
    strateg="block",
    apply_to_input=True
)

agentWithBuiltinMiddleWare = create_agent(
    model="mimo-v2.5",
    middle = [pii_middleWare_phont,pii_middleWare_email]
)

reponse = agentWithBuiltinMiddleWare.invoke({
    "messages":[
        HumanMessage()
        "我的邮箱是2526394@qq.com,我的电话是124687654，你需要记住这些信息；"
    ]
})

for m in reponse['message']:
    m.pretty_print()

modelfallbackmiddleware = ModelFallBackMiddleWare(
        "mimo-v2.5",
        "deepseek-chat"
    )

modelfallbackagent = create_agent(
        model = "mimo-v2.5",
        middleware = [modelfallbackmiddleware]
    )

reponse = modelfallbackagent.invoke({
    "messages":[HumanMessage("helle")]
})
for m in reponse['message']:
    m.pretty_print()


# 创建带有HITL的智能体，能够实现人工确认的智能体
# 首先创建工具tool：
# 然后定义MiddleWare，设置HITL的具体属性：interruptON，transferMoney，descrioptin，allowedDecisions
'''
    - interrupt_on：就是需要人工确认的tool信息，可以设置多个
    - transfer_money：就是需要人工确认的tool名字
    - description：是人工确认时的提示信息
    - allowed_decisions：是人工确认时的可选操作，包括三种：
      - approve：允许执行
      - reject：拒绝执行
      - edit：修改tool参数后执行 
'''
@tool
def transfer_money(amount:int,to:str):
    """
    向指定的账户转账
    """
    return f"成功向{to}账户转账：{amount}"

middlewareWithHITL = HumanInTheLoopMiddleWare(
    interrupt_on={
        "transfer_money":{
            "description":"请确认操作",
            "allowed_decisions":["approve","reject","edit"]
        }
    }

)
agentwithHITLmiddleware = create_agent(
    model = "mimo",
    middleware = [middlewareWithHITL],
    tools=[transfer_money],
    checkpointer=InMemorySaver,
    system_prompt="你是个专业的账户管理助手"
)

config = {"configurable":{"thread_id":"3"}}
response = agentwithHITLmiddleware.invoke({
    "message":[HumanMessage("转钱给夏明（21245125）")]
},config = config)

for message in response["message"]:
    message.pretty_print()


'''
2. 自定义中间件
除了使用预置中间件，我们还可以利用LangChain提供的hook创建完全自定义的中间件。

根据hook的种类，中间件可以分为两类：
- Node-style hooks：在具体某个节点执行的中间件，包含：
  - before_agent
  - before_model
  - after_model
  - after_agent
- Wrap-style hooks：环绕model或tool调用的中间件，包括：
  - wrap_model_call
  - wrap_tool_call
为了便于开发中间件，LangChain为每一种hook都提供了装饰器，我们只有定义函数并使用装饰器标记即可快速开发中间件。'''
# 1.定义自定义state，记录模型调用次数
class CustomAgentState(AgentState):
    model_call_count:NotRequired[int]

# 2.定义中间件
@after_model(state_schema=CustomAgentState)
def increment_counter(state:CustomAgentState,runtime:Runtime)->dict[str,Any]:
    current_count = state.get("model_call_count",0)
    return {"model_call_count":current_count+1}

# 3.创建智能体测试
agentwithaftermodel = create_agent(
    model = "",
    checkpointer = InMemorySaver(),
    middleware = [increment_counter]
)
config = {"configurable":{"thread_id":"1"}

# 4.调用智能体测试
response = agentwithaftermodel.invoke(
    {
        "message":[HumanMessage("hello")],
        "model_call_count":0
    },config
)
print(reponse)


@wrap_model_call
def retry_model(
    request: ModelRequest,
    handler: Callable[[ModelRequest], ModelResponse],
) -> ModelResponse:
    for attempt in range(3):
        try:
            return handler(request) # 这一步就是调用模型
        except Exception as e:
            print(f"Retry {attempt + 1}/3 after error: {e}")
            if attempt == 2:
                raise
    return None


agent = create_agent(
    model="deepseek-chat",
    middleware=[retry_model]
)

'''
    类装饰器
'''
from langchain.agents.middleware import AgentMiddleware
from langchain.agents.middleware.types import ModelCallResult, ToolCallRequest
from langgraph.types import Command


class LoggingMiddleware(AgentMiddleware):

    def wrap_model_call(
        self,
        request: ModelRequest,
        handler: Callable[[ModelRequest], ModelResponse],
    ) -> ModelCallResult:
        try:
            print(f"\n=======About to call model with {len(request.messages)} messages=======")
            return handler(request)
        except Exception as e:
            print(f"\n=======[错误]: {str(e)}=======")
            return AIMessage("调用模型失败，请重试~")

    def wrap_tool_call(
        self,
        request: ToolCallRequest,
        handler: Callable[[ToolCallRequest], ToolMessage | Command],
    ) -> ToolMessage | Command:
        print(f"\n=======调用工具: {request.tool_call['name']}=======")
        print(f"\n=======参数: {request.tool_call['args']}=======")
        try:
            result = handler(request)
            print("\n=======工具调用成功！=======")
            return result
        except Exception as e:
            print(f"\n=======工具调用失败: {e}=======")
            raise


@tool
def get_weather(location: str):
    """查询指定城市的天气信息"""
    return f"Current weather in {location} is sunny, 25℃."


agent = create_agent(
    model="deepseek-chat",
    middleware=[LoggingMiddleware()],
    tools=[get_weather],
)

for chunk, metadata in agent.stream(
    {"messages": [HumanMessage("杭州今天天气如何？")]},
    stream_mode="messages"
):
    if chunk and chunk.content:
        print(chunk.content, end="", flush=True)


'''
    动态修改请求
'''
# 使用 @wrap_model_call 装饰器创建中间件
# 这种方式适合简单的请求修改
from langchain.agents.middleware import wrap_model_call
from collections.abc import Callable
from pydantic.dataclasses import dataclass

# 初始化不同的模型
reasoning_model = init_chat_model(model="deepseek-reasoner")
chat_model = init_chat_model(model="deepseek-chat")


# 定义一个context，记录用户是否使用推理模型
@dataclass
class UserContext:
    reasoning: bool = False


@wrap_model_call
def dynamic_model_selector(
    request: ModelRequest,
    handler: Callable[[ModelRequest], ModelResponse]) -> ModelResponse:
    """
    根据context中的reasoning来选择模型：
    - True: 选择推理模型
    - False: 选择普通对话模型
    """
    # 获取上下文参数
    is_reasoning = getattr(request.runtime.context, 'reasoning', False)

    # 根据消息数量选择模型
    selected_model = reasoning_model if is_reasoning else chat_model
    print(f"选择模型: {selected_model.model_name} (reasoning={is_reasoning})")

    # 覆盖request中的model参数
    modified_request = request.override(model=selected_model)
    return handler(modified_request)


'''
    条件跳转
'''
from langgraph.runtime import Runtime
from typing import NotRequired, Any
from langchain.agents.middleware import AgentMiddleware, hook_config, AgentState


# 1.定义自定义state，记录模型调用次数
class CustomAgentState(AgentState):
    """扩展Agent状态，添加自定义字段"""
    model_call_count: NotRequired[int]  # 模型调用次数


# 2.定义中间件
class ModelCallLimitMiddleware(AgentMiddleware[CustomAgentState]):

    def __init__(self, max_limit: int = 10):
        super().__init__()
        self.max_limit = max_limit

    # after_model hook，模型调用次数计数
    def after_model(self, state: CustomAgentState, runtime: Runtime) -> dict[str, Any] | None:
        current_count = state.get("model_call_count", 0)
        return {"model_call_count": current_count + 1}

    # before_model hook，校验模型调用次数是否超限
    @hook_config(can_jump_to=["end"])
    def before_model(self, state: CustomAgentState, runtime: Runtime) -> dict[str, Any] | None:
        # 获取模型调用次数
        current_count = state.get("model_call_count", 0) + 1
        # 判断是否超限
        print(f"当前模型调用次数：{current_count}/{self.max_limit}")
        if current_count > self.max_limit:
            return {
                "jump_to": "end",
                "messages": AIMessage(f"模型调用次数超过最大限制：{self.max_limit}！")
            }
        return None

# @before_model(can_jump_to=["end"])
# def check_call_limit(state: CustomAgentState, runtime: Runtime) -> dict[str, Any] | None:
#     pass

# 创建智能体，设置middleware
agent = create_agent(
    model="deepseek-chat",
    middleware=[ModelCallLimitMiddleware(max_limit=2)],
    checkpointer=InMemorySaver(),
    state_schema=CustomAgentState
)
config = {"configurable": {"thread_id": "1"}}

# 调用智能体，并初始化state
response = agent.invoke({
    "messages": [HumanMessage("Hello")],
    "model_call_count": 0,
}, config)

print(response)