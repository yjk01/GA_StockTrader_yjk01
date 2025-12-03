# Author: YJ
# Date: 03/07/25

import random
import csv
import os
from datetime import datetime


def load_data(file_path):
    dates = []
    prices = []
    
    with open(file_path, 'r') as csv_file:
        reader = csv.DictReader(csv_file)
        for row in reader:
            try:
                date_str = row.get('Date')
                if not date_str:
                    date_str = next(iter(row.values()))
                
                date_formats = ['%m/%d/%y', '%m/%d/%Y', '%Y-%m-%d', '%d/%m/%Y', '%d-%m-%Y']
                date_obj = None
                for fmt in date_formats:
                    try:
                        date_obj = datetime.strptime(date_str, fmt)
                        break
                    except ValueError:
                        continue
                
                if date_obj is None:
                    raise ValueError(f"bad: {date_str}")
                
                price = None
                if 'Price' in row and row['Price']:
                    price = float(row['Price'])
                elif 'Close' in row and row['Close']:
                    price = float(row['Close'])
                else:
                    columns = list(row.keys())
                    if len(columns) > 1:
                        price = float(row[columns[1]])
                
                if price is None:
                    raise ValueError(f"bad row fix please thank you: {row}")
                
                dates.append(date_obj)
                prices.append(price)
            except ValueError:
                pass
    
    # Sort and returnn
    sorted_data = sorted(zip(dates, prices), key=lambda x: x[0])
    sorted_dates, sorted_prices = zip(*sorted_data) if sorted_data else ([], [])
    
    return sorted_dates, sorted_prices

def cal_sma(prices, period):
    if len(prices) < period:
        return [None] * len(prices)
    
    result = [None] * (period - 1)

    for i in range(len(prices) - period + 1):
        window = prices[i:i + period]
        result.append(sum(window) / period)

    return result

def cal_ema(prices, period):
    if len(prices) < period:
        return [None] * len(prices)
    
    alpha = 2 / (period + 1)
    result = [None] * (period - 1)
    result.append(sum(prices[:period]) / period) 
    
    for i in range(period, len(prices)):
        ema = prices[i] * alpha + result[-1] * (1 - alpha)
        result.append(ema)

    return result

def cal_max(prices, period):
    if len(prices) < period:
        return [None] * len(prices)
    
    result = [None] * (period - 1)
    for i in range(len(prices) - period + 1):
        window = prices[i:i + period]
        result.append(max(window))

    return result

def parse_rule(rule_string, start_idx):
    operator = rule_string[start_idx]
    period = int(rule_string[start_idx + 1:start_idx + 4])

    return operator, period

def eval_rule(prices, operator, period):
    if period == 0:
        return [False] * len(prices)
    
    if operator == 's':
        return [p > s if s is not None else False for p, s in zip(prices, cal_sma(prices, period))]
    elif operator == 'e':
        return [p > e if e is not None else False for p, e in zip(prices, cal_ema(prices, period))]
    elif operator == 'm':
        return [p > m if m is not None else False for p, m in zip(prices, cal_max(prices, period))]
    raise ValueError(f"Invalid fix: {operator}")

def buy_sell(prices, rule_string):
    # 1st rule
    rule1, period1 = parse_rule(rule_string, 0)
    signal1 = eval_rule(prices, rule1, period1)
    
    # 2nd
    rule2, period2 = parse_rule(rule_string, 5)
    signal2 = eval_rule(prices, rule2, period2)
    
    # 3rd
    rule3, period3 = parse_rule(rule_string, 10)
    signal3 = eval_rule(prices, rule3, period3)
    
    # Combine
    conn1 = rule_string[4]
    conn2 = rule_string[9]
    
    if conn1 == '&':
        signal1_2 = [s1 and s2 for s1, s2 in zip(signal1, signal2)]
    else:  # conn1 == '|'
        signal1_2 = [s1 or s2 for s1, s2 in zip(signal1, signal2)]
        
    if conn2 == '&':
        final_signal = [s1_2 and s3 for s1_2, s3 in zip(signal1_2, signal3)]
    else:  # conn2 == '|'
        final_signal = [s1_2 or s3 for s1_2, s3 in zip(signal1_2, signal3)]
        
    return final_signal

def trade(dates, prices, signal, capital=20000, fee=7):
    main = capital
    gain = 0                
    shares = 0
    transactions = []
    
    for i in range(1, len(prices)):
        current_price = prices[i]
        
        # Buy
        if signal[i] and not signal[i-1]:
            if main >= fee:
                shares_to_buy = (main - fee) // current_price
                if shares_to_buy > 0:
                    main -= (shares_to_buy * current_price + fee)
                    shares += shares_to_buy
        
        # Sell
        elif not signal[i] and signal[i-1]:
            if shares > 0:
                sale_value = shares * current_price - fee
                gain += sale_value
                shares = 0
        
        # Restore capital
        if main < capital and gain > 0:
            amount_needed = capital - main
            transfer = min(amount_needed, gain)
            main += transfer
            gain -= transfer
    
    # Sell remaining shares at the end
    if shares > 0:
        final_price = prices[-1]
        sale_value = shares * final_price - fee
        gain += sale_value
    
    total_capital = main + gain
    if len(prices) > 0 and not any(signal):  # No trades were made
        total_capital /= 2
    
    return total_capital, []  # Return empty list instead of transactions
def create_random_rule():
    rules = ['s', 'e', 'm']
    logic = ['&', '|']
    
    random.shuffle(rules)
    
    num_active = random.randint(1, 3)
    
    rule = ""
    
    # 756 = average trading days in a year * 3
    rule += rules[0]
    rule += f"{random.randint(1, 756):03d}" if 1 <= num_active else "000"
    
    rule += random.choice(logic)
    rule += rules[1] 
    rule += f"{random.randint(1, 756):03d}" if 2 <= num_active else "000"
    
    rule += random.choice(logic)
    rule += rules[2]
    rule += f"{random.randint(1, 756):03d}" if 3 <= num_active else "000"
    
    return rule

def mutation(rule):
    rule_list = list(rule)
    mutation_point = random.randint(0, len(rule) - 1)
    
    if mutation_point in [0, 5, 10]:  # rules
        rule_list[mutation_point] = random.choice(['s', 'e', 'm'])

    elif mutation_point in [4, 9]:  # logic
        rule_list[mutation_point] = random.choice(['&', '|'])

    else:  # number
        if mutation_point in [1, 2, 3]:
            period_start = 1
        elif mutation_point in [6, 7, 8]:
            period_start = 6
        else: 
            period_start = 11
            
        new_period = f"{random.randint(1, 756):03d}"
        for i in range(3):
            rule_list[period_start + i] = new_period[i]
    
    return ''.join(rule_list)

def crossover(rule1, rule2):
    point = random.randint(1, len(rule1) - 1)

    return rule1[:point] + rule2[point:], rule2[:point] + rule1[point:]

def initialize_pop(size):
    return [create_random_rule() for _ in range(size)]

def eval_pop(population, training_data):

    fitness_scores = []

    for individual in population:
        total_return = 0

        for dates, prices in training_data.values():
            signal = buy_sell(prices, individual)
            final_balance, _ = trade(dates, prices, signal)
            total_return += final_balance

        fitness_scores.append(total_return)

    return fitness_scores

def select_parents(population, fitness_scores):
    
    total_fitness = sum(fitness_scores)
    if total_fitness == 0:
        
        return random.choices(population, k=len(population))
    
    selection_probs = [score / total_fitness for score in fitness_scores]
    parents = random.choices(population, weights=selection_probs, k=len(population))
    return parents

def next_gen(parents, crossover_prob, mutation_prob):
    
    next_generation = []

    for i in range(0, len(parents), 2):
        parent1 = parents[i]
        parent2 = parents[i + 1] if i + 1 < len(parents) else parents[0]
        
        # Crossover
        if random.random() < crossover_prob:
            offspring1, offspring2 = crossover(parent1, parent2)
        else:
            offspring1, offspring2 = parent1, parent2
        
        # Mutation
        if random.random() < mutation_prob:
            offspring1 = mutation(offspring1)

        if random.random() < mutation_prob:
            offspring2 = mutation(offspring2)
        
        next_generation.extend([offspring1, offspring2])
    
    return next_generation[:len(parents)] 


def main():
    data_folder = "data"  
    test_data_folder = "test_data" 
    
    all_files = [f for f in os.listdir(data_folder) if f.endswith('.csv')][:5]
    if not all_files:
        print(f"fix this")
        return
    
    training_data = {}
    for file in all_files:
        ticker = file.split('.')[0]
        file_path = os.path.join(data_folder, file)
        dates, prices = load_data(file_path)
        if dates and prices:
            training_data[ticker] = (dates, prices)
    
    if not training_data:
        print("No training data")
        return
    
    # GA params
    population_size = 20
    generations = 200
    crossover_prob = 0.8
    mutation_prob = 0.001
    
    population = initialize_pop(population_size)
    best_rule = None
    best_overall_fitness = 0
    
    print("Generation,Generation Best,Best Overall")
    
    # GA
    for gen in range(generations):
        fitness_scores = eval_pop(population, training_data)
        
        best_fitness = max(fitness_scores)
        best_index = fitness_scores.index(best_fitness)
        
        if best_fitness > best_overall_fitness:
            best_overall_fitness = best_fitness
            best_rule = population[best_index]
        
        print(f"{gen},{best_fitness:.2f},{best_overall_fitness:.2f}")
        
        parents = select_parents(population, fitness_scores)
        population = next_gen(parents, crossover_prob, mutation_prob)
    
    if not best_rule:
        print("no good trading rule.")
        return
    
    print(f"\nBest rule: {best_rule}")
    
    # Training results
    print("\nTraining Results:")
    print("Ticker,Final Balance")
    for ticker, (dates, prices) in training_data.items():
        signal = buy_sell(prices, best_rule)
        final_balance, _ = trade(dates, prices, signal)
        print(f"{ticker},{final_balance:.2f}")
    
    # Validation data
    test_files = [f for f in os.listdir(test_data_folder) if f.endswith('.csv')]
    
    if test_files:
        print("\n--- Validation Data INCOMING ---")
        print("Ticker,Final Balance,Profit,Profit Percentage")
        test_results = []
        
        for file in test_files:
            ticker = file.split('.')[0]
            file_path = os.path.join(test_data_folder, file)
            
            dates, prices = load_data(file_path)
            if dates and prices:
                signal = buy_sell(prices, best_rule)
                final_balance, _ = trade(dates, prices, signal, capital=100000)
                
                profit = final_balance - 100000
                profit_percentage = (final_balance / 100000 - 1) * 100
                
                test_results.append({
                    'ticker': ticker,
                    'final_balance': final_balance,
                    'profit': profit,
                    'profit_percentage': profit_percentage
                })
                
                print(f"{ticker},{final_balance:.2f},{profit:.2f},{profit_percentage:.2f}")
        
        if test_results:
            avg_profit = sum(result['profit'] for result in test_results) / len(test_results)
            avg_profit_pct = sum(result['profit_percentage'] for result in test_results) / len(test_results)
            
            best_performer = max(test_results, key=lambda x: x['profit_percentage'])
            worst_performer = min(test_results, key=lambda x: x['profit_percentage'])
            
            print("\nSummary of Validation Data:")
            print(f"Average profit,{avg_profit:.2f}")
            print(f"Average profit percentage,{avg_profit_pct:.2f}")
            print(f"Best performer,{best_performer['ticker']},{best_performer['profit_percentage']:.2f}")
            print(f"Worst performer,{worst_performer['ticker']},{worst_performer['profit_percentage']:.2f}")
            
if __name__ == "__main__":
    main()