import discord
from discord.ext import commands
import logging
import os
from dotenv import load_dotenv
import json
import random

load_dotenv()
token = os.getenv('DISCORD_TOKEN')

handler = logging.FileHandler(filename='discord.log', encoding='utf-8', mode='w')
intents = discord.Intents.default()
intents.message_content = True
intents.members = True

bot = commands.Bot(command_prefix='!', intents=intents)

# function to get a random question from the questions.json file

def get_random_question():

    with open('questions.json', 'r') as f:
        questions = json.load(f)
        array = questions['questionPairs']
        categories = [q['category'] for q in array]
        random_category = random.choice(categories)
        random_questions = [q for q in array if q['category'] == random_category]
        return random.choice(random_questions)

@bot.event
async def on_ready():
    print(f'Logged in as {bot.user.name} ({bot.user.id})')
    print('------')
    
@bot.event
async def on_message(message):
    if message.author == bot.user:
        return
    if 'shit' in message.content.lower():
        await message.delete()
        await message.channel.send(f"Please be respectful, {message.author.mention}!")
    
    await bot.process_commands(message)
    
@bot.command()
async def hello(ctx):
    await ctx.send(f"Hello, {ctx.author.mention}!")
    
@bot.command()
async def send_dm(ctx, *, msg):
    await ctx.author.send(f"You said: {msg}")
  
# Get users in a voice channel of user    
@bot.command()
async def users(ctx):
    voice_state = ctx.author.voice
    if voice_state:
        for members in voice_state.channel.members:
            print(members)
        await ctx.send(f"{ctx.author.mention} is in {voice_state.channel.name} and there are {len(voice_state.channel.members)} others in the channel.")
        
    else:
        await ctx.send(f"{ctx.author.mention} is not in a voice channel")
        
@bot.command()
async def question(ctx):
    random_question = get_random_question()
    print(f"Random question: {random_question}")
    await ctx.send(f"Here's your question: {random_question['normal']} and {random_question['imposter']}")
    
@bot.command()
async def play(ctx):
    voice_state = ctx.author.voice
    if voice_state:
        random_question = get_random_question()
        for members in voice_state.channel.members:
            await members.send(f"Here's your question: {random_question['normal']}")
    else:
        await ctx.send(f"{ctx.author.mention} is not in a voice channel")

bot.run(token, log_handler=handler, log_level=logging.DEBUG)