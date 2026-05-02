import asyncio
import random
import discord
import pymongo as pm
from discord.ext import commands
from discord.client import Client
from langchain_openai import ChatOpenAI
from langchain.messages import SystemMessage, HumanMessage
from pydantic import BaseModel, Field, config
from langchain.agents import create_agent
from langchain.agents.structured_output import ToolStrategy
from langgraph.checkpoint.memory import InMemorySaver
from langchain.agents.middleware import SummarizationMiddleware
from langchain_core.runnables import RunnableConfig

# Create an instance of the ChatOllama class with the specified model name and parameters.
# Note: Ollama should be running and Gemma4:e4b or your specified model should be downloaded
# for this to work.

inference_server_url = "http://0.0.0.0:8000/v1"
# subprocess.run(["ollama", "pull", model_name], check=True)

model_name = "Qwen/Qwen3-4B-AWQ"

intents=discord.Intents.all()

class Response(BaseModel):
    response: str = Field(description="Final Response to the user.")

class Base_Cogs(commands.Cog):
    def __init__(self, bot):
        self.barking = {}
        self.barklock = {}
        self.bot = bot
        # self.checkpointer = InMemorySaver()
        self.config: RunnableConfig = {"configurable": {"thread_id": "2"}}
        self.llm = ChatOpenAI(
            model=model_name,
            temperature=1.0,
            api_key="",
            base_url=inference_server_url,
            top_p=0.95
        )
        self.chat_agent = create_agent(
            model=self.llm,
            # middleware=[
            #     SummarizationMiddleware(
            #         model=self.llm,
            #         trigger=("tokens", 4000),
            #         keep=("messages", 20)
            #     )
            # ],
            system_prompt=SystemMessage(
            content="You are a helpful assistant. " +
                "Reserve your final answer for the response."
            ),
            response_format=ToolStrategy(
                schema=Response,
                tool_message_content="Use this tool to provide your final response to the user."
            ),
            # checkpointer=self.checkpointer
        )

    @commands.Cog.listener()
    async def on_command_error(self, ctx, error):
        message = str(ctx.author.mention) + " "
        print(f"Error: {error}")
        if isinstance(error, commands.errors.CommandNotFound):
            message += "Command not found."
        elif isinstance(error, commands.errors.MissingRequiredArgument):
            message += "Missing arguments."
        elif isinstance(error, commands.errors.CommandInvokeError):
            message += "Something's wrong on my end."
        elif isinstance(error, commands.errors.CheckFailure):
            message += str(error)
        else:
            print(f"Unhandled error: {error}")
            message += "Something went wrong."
        await ctx.send(message)

    @commands.Cog.listener()
    async def on_ready(self):
        # client = pm.MongoClient('mongodb://localhost:27017/')
        # curDB = client['chai_db']
        # print(f'Connected to database {curDB}')
        print('Chai has connected to discord!')

    @commands.command(name='bark', help='she will bark for you.')
    async def bark(self, ctx, *content):
        try:
            self.barking[ctx.guild.id].append(' '.join(content) if len(content) > 0 else "Bark!")
        except:
            self.barking[ctx.guild.id] = [' '.join(content) if len(content) > 0 else "Bark!"]
        if ctx.guild.id not in self.barklock:
            self.barklock[ctx.guild.id] = False
        if self.barklock[ctx.guild.id] == False:
            self.barklock[ctx.guild.id] = True
            while len(self.barking[ctx.guild.id]) > 0:
                msg = self.barking[ctx.guild.id].pop(0)
                barks = random.randint(5, 16)
                for _ in range(barks):
                    await ctx.send(msg)
                    await asyncio.sleep(0.5)
            self.barklock[ctx.guild.id] = False
    
    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        print(f"Received message: {message.content} from {message.author}")
        if self.bot.user.mentioned_in(message):
            print("Message mentions the bot, processing...")
            response = await self.chat_agent.ainvoke({
                "messages": [HumanMessage(content=message.content[1:])]
            }, config=self.config)
            response = response['structured_response']['response']
            print(f"Generated response: {response}")
            await message.channel.send(response)
            print(f"Sent response:")

async def setup(bot):
    await bot.add_cog(Base_Cogs(bot))