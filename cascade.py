def run(costs, budget, invoke):
    if (type(budget) is not int or budget < 0
        or type(costs) is not list
        or any(type(c) is not int or c <= 0 for c in costs)):
        raise ValueError("invalid budget or costs")
    spent = 0
    for i, cost in enumerate(costs):
        if spent + cost > budget:
            break
        spent += cost  # charge before invoking: timeouts and junk still bill
        try:
            answer = invoke(i)
        except TimeoutError:
            continue
        if isinstance(answer, str) and answer.strip():
            return answer, spent
    return None, spent
