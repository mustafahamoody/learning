"""The card game from chapter 1."""
import torch
import torch.nn.functional as F


def deal(B, N=8):
    letters = torch.rand(B, 26).argsort(1)[:, :N]     # N different letters
    numbers = torch.randint(10, (B, N))
    pick = torch.randint(N, (B, 1))                   # which card we'll ask about
    return letters, numbers, letters.gather(1, pick), numbers.gather(1, pick).squeeze(1)


def train(model, steps=2000):
    opt = torch.optim.Adam(model.parameters(), lr=3e-3)
    for i in range(steps + 1):
        letters, numbers, called, answer = deal(256)
        loss = F.cross_entropy(model(letters, numbers, called), answer)
        opt.zero_grad(); loss.backward(); opt.step()
        if i % 500 == 0:
            letters, numbers, called, answer = deal(4000)
            right = (model(letters, numbers, called).argmax(1) == answer).float().mean()
            print(f"step {i:4d}   {right:.0%} right")
