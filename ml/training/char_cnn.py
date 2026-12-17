"""Character-level Deep Learning model (CharCNN-BiLSTM) for URL phishing detection."""

from __future__ import annotations

import string
from typing import Iterable

import numpy as np
import torch
import torch.nn as nn

PRINTABLE_CHARS = string.ascii_lowercase + string.digits + string.punctuation + " "
PAD_IDX = 0
UNK_IDX = 1
CHAR_TO_IDX: dict[str, int] = {ch: idx + 2 for idx, ch in enumerate(PRINTABLE_CHARS)}
VOCAB_SIZE = len(CHAR_TO_IDX) + 2
MAX_URL_LEN = 200


def encode_url(url: str, max_len: int = MAX_URL_LEN) -> np.ndarray:
    """Encode a URL string into a fixed-length integer sequence."""
    s = (url or "").strip().lower()[:max_len]
    arr = np.full(max_len, PAD_IDX, dtype=np.int64)
    for i, ch in enumerate(s):
        arr[i] = CHAR_TO_IDX.get(ch, UNK_IDX)
    return arr


def encode_urls(urls: Iterable[str], max_len: int = MAX_URL_LEN) -> torch.Tensor:
    """Batch-encode URLs into a LongTensor of shape (N, max_len)."""
    encoded = np.stack([encode_url(u, max_len=max_len) for u in urls], axis=0)
    return torch.from_numpy(encoded)


class CharCNNBiLSTM(nn.Module):
    """Character-level Embedding + Multi-Scale 1D CNN + BiLSTM binary classifier."""

    def __init__(
        self,
        vocab_size: int = VOCAB_SIZE,
        embed_dim: int = 48,
        num_filters: int = 64,
        lstm_hidden: int = 64,
        dropout: float = 0.3,
    ) -> None:
        super().__init__()
        self.embedding = nn.Embedding(vocab_size, embed_dim, padding_idx=PAD_IDX)
        self.conv3 = nn.Sequential(
            nn.Conv1d(embed_dim, num_filters, kernel_size=3, padding=1),
            nn.BatchNorm1d(num_filters),
            nn.ReLU(),
        )
        self.conv5 = nn.Sequential(
            nn.Conv1d(embed_dim, num_filters, kernel_size=5, padding=2),
            nn.BatchNorm1d(num_filters),
            nn.ReLU(),
        )
        self.pool = nn.MaxPool1d(kernel_size=4, stride=4)
        self.bilstm = nn.LSTM(
            input_size=num_filters * 2,
            hidden_size=lstm_hidden,
            batch_first=True,
            bidirectional=True,
        )
        self.dropout = nn.Dropout(dropout)
        self.classifier = nn.Sequential(
            nn.Linear(lstm_hidden * 2 + num_filters * 2, 64),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(64, 1),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        emb = self.embedding(x)  # (B, L, E)
        emb_t = emb.transpose(1, 2)  # (B, E, L)
        c3 = self.conv3(emb_t)
        c5 = self.conv5(emb_t)
        conv_cat = torch.cat([c3, c5], dim=1)  # (B, 2*F, L)

        # Global max pool over conv features
        conv_pool = torch.amax(conv_cat, dim=2)  # (B, 2*F)

        # Downsample sequence 4x before BiLSTM for fast CPU/GPU inference & training
        lstm_in = self.pool(conv_cat).transpose(1, 2)  # (B, L/4, 2*F)
        lstm_out, _ = self.bilstm(lstm_in)  # (B, L/4, 2*H)
        lstm_pool = torch.mean(lstm_out, dim=1)  # (B, 2*H)

        combined = self.dropout(torch.cat([conv_pool, lstm_pool], dim=1))
        return self.classifier(combined).squeeze(-1)
