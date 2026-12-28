"""The transformer from chapter 4, so chapter 5 can import it."""
import torch
import torch.nn as nn
import torch.nn.functional as F

class Attention(nn.Module):
    def __init__(self, C, heads, T_max):
        super().__init__()
        self.heads = heads
        self.query = nn.Linear(C, C, bias=False)
        self.key   = nn.Linear(C, C, bias=False)
        self.value = nn.Linear(C, C, bias=False)
        self.proj  = nn.Linear(C, C, bias=False)             # mixes the heads
        self.register_buffer("past", torch.tril(torch.ones(T_max, T_max)).bool())

    def split(self, x):                                      # (B, T, C) -> (B, heads, T, D)
        B, T, C = x.shape
        return x.view(B, T, self.heads, C // self.heads).transpose(1, 2)

    def forward(self, x):
        B, T, C = x.shape
        q, k, v = self.split(self.query(x)), self.split(self.key(x)), self.split(self.value(x))
        scores = q @ k.transpose(-2, -1) / (C // self.heads)**0.5
        scores = scores.masked_fill(~self.past[:T, :T], float("-inf"))
        self.weights = F.softmax(scores, dim=-1)             # kept so we can look later
        return self.proj((self.weights @ v).transpose(1, 2).reshape(B, T, C))

class MLP(nn.Module):
    def __init__(self, C):
        super().__init__()
        self.up, self.down = nn.Linear(C, 4 * C), nn.Linear(4 * C, C)

    def forward(self, x):
        return self.down(F.gelu(self.up(x)))                 # GELU: a ReLU with a soft corner

class Block(nn.Module):
    def __init__(self, C, heads, T_max):
        super().__init__()
        self.norm1, self.attn = nn.LayerNorm(C), Attention(C, heads, T_max)
        self.norm2, self.mlp  = nn.LayerNorm(C), MLP(C)

    def forward(self, x):
        x = x + self.attn(self.norm1(x))                     # gather
        x = x + self.mlp(self.norm2(x))                      # think
        return x

class GPT(nn.Module):
    def __init__(self, vocab=65, C=128, heads=4, layers=4, T_max=128):
        super().__init__()
        self.token_emb = nn.Embedding(vocab, C)
        self.pos_emb   = nn.Embedding(T_max, C)
        self.blocks    = nn.ModuleList([Block(C, heads, T_max) for _ in range(layers)])
        self.norm      = nn.LayerNorm(C)
        self.head      = nn.Linear(C, vocab, bias=False)
        for p in self.parameters():
            if p.dim() == 2: nn.init.normal_(p, std=0.02)    # start small

    def forward(self, ids):                                  # (B, T)
        x = self.token_emb(ids) + self.pos_emb(torch.arange(ids.shape[1], device=ids.device))
        for block in self.blocks:
            x = block(x)
        return self.head(self.norm(x))                       # (B, T, 65)
