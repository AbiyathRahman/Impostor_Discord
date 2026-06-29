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
active_games = {}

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
    
    
    
    
def find_game_for_player(user_id):
    for guild_id, game in active_games.items():
        if user_id in game['players']:
            return game
    return None

async def post_reveal_prep(game):
    channel = bot.get_channel(game['channel_id'])

    lines = ["**Everyone has answered! Here's what they said:**\n"]

    for user_id, answer in game['answers'].items():
        user = bot.get_user(user_id)
        username = user.name if user else f"Unknown User ({user_id})"
        lines.append(f"**{username}:** {answer}")

    lines.append("\nDiscuss amongst yourselves, then type `!reveal` to find out who the impostor was.")

    message_text = "\n".join(lines)
    await channel.send(message_text)
    
    

async def handle_dm_answer(message):
    user_id = message.author.id
    game = find_game_for_player(user_id)

    if game is None:
        return  # not currently in a game, ignore this DM

    if user_id in game['answers']:
        await message.channel.send(f"Your answer has already been recorded, {message.author.mention}.")
        return

    game['answers'][user_id] = message.content
    await message.channel.send(f"Your answer has been recorded, {message.author.mention}.")

    if len(game['answers']) == len(game['players']):
        await message.channel.send("Everyone's answered! (next: post reveal-prep to the channel)")
        await post_reveal_prep(game)
    
    
@bot.event
async def on_message(message):
    if message.author == bot.user:
        return
    
    if message.guild is None:  # Check if the message is a DM
        await handle_dm_answer(message)
    
    await bot.process_commands(message)
    
  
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
    if ctx.guild.id in active_games:
        await ctx.send("A game is already in progress. Finish it with `!reveal` before starting a new one.")
        return

    voice_state = ctx.author.voice
    if not voice_state:
        await ctx.send(f"{ctx.author.mention} is not in a voice channel")
        return

    members = [m for m in voice_state.channel.members if not m.bot]

    if len(members) < 3:
        await ctx.send(f"Need at least 3 people in the voice channel to play (currently {len(members)}).")
        return

    question_pair = get_random_question()
    imposter = random.choice(members)

    active_games[ctx.guild.id] = {
        "players": [m.id for m in members],
        "imposter_id": imposter.id,
        "question_pair": question_pair,
        "answers": {},
        "channel_id": ctx.channel.id
    }

    for member in members:
        question_text = question_pair['imposter'] if member.id == imposter.id else question_pair['normal']
        await member.send(f"Here's your question: {question_text}")
        
        
@bot.command()
async def reveal(ctx):
    game = active_games.get(ctx.guild.id)

    if game is None:
        await ctx.send("There's no active game right now. Start one with `!play`.")
        return

    if len(game['answers']) < len(game['players']):
        missing = len(game['players']) - len(game['answers'])
        await ctx.send(f"Not everyone has answered yet! Still waiting on {missing} player(s).")
        return

    imposter = bot.get_user(game['imposter_id'])
    imposter_name = imposter.name if imposter else f"Unknown User ({game['imposter_id']})"

    normal_question = game['question_pair']['normal']
    imposter_question = game['question_pair']['imposter']

    message_text = (
        f"**The impostor was: {imposter_name}!**\n\n"
        f"**Everyone else's question:** {normal_question}\n"
        f"**Impostor's question:** {imposter_question}"
    )

    await ctx.send(message_text)

    # Clear the game so a new one can be started fresh
    del active_games[ctx.guild.id]

bot.run(token, log_handler=handler, log_level=logging.DEBUG)