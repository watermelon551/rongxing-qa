import torch, torch.nn as nn
STEPS_PER_DAY=288
class SpatioTemporalBlock(nn.Module):
    def __init__(self, d_model, n_heads=4, dropout=0.1):
        super().__init__()
        # Temporal Self-Attention (per node across T)
        self.t_attn = nn.MultiheadAttention(d_model, n_heads, dropout=dropout, batch_first=True)
        self.t_norm1 = nn.LayerNorm(d_model)
        self.t_ffn = nn.Sequential(
            nn.Linear(d_model, d_model * 2),
            nn.GELU(),
            nn.Dropout(dropout),
            nn.Linear(d_model * 2, d_model),
            nn.Dropout(dropout),
        )
        self.t_norm2 = nn.LayerNorm(d_model)

        # Spatial Self-Attention + Adaptive Graph Diffusion (per timestep across N nodes)
        self.s_attn = nn.MultiheadAttention(d_model, n_heads, dropout=dropout, batch_first=True)
        self.s_norm1 = nn.LayerNorm(d_model)
        self.graph_lin = nn.Linear(d_model, d_model)
        self.s_ffn = nn.Sequential(
            nn.Linear(d_model, d_model * 2),
            nn.GELU(),
            nn.Dropout(dropout),
            nn.Linear(d_model * 2, d_model),
            nn.Dropout(dropout),
        )
        self.s_norm2 = nn.LayerNorm(d_model)

    def forward(self, h, adp_adj):
        # h: (B, T, N, D)
        B, T, N, D = h.shape
        # 1. Temporal attention
        ht = h.permute(0, 2, 1, 3).reshape(B * N, T, D)
        t_out, _ = self.t_attn(ht, ht, ht, need_weights=False)
        ht = self.t_norm1(ht + t_out)
        ht = self.t_norm2(ht + self.t_ffn(ht))
        h = ht.reshape(B, N, T, D).permute(0, 2, 1, 3)

        # 2. Spatial attention + adaptive graph propagation
        hs = h.reshape(B * T, N, D)
        s_out, _ = self.s_attn(hs, hs, hs, need_weights=False)
        g_out = torch.einsum("nm,bmd->bnd", adp_adj, self.graph_lin(hs))
        hs = self.s_norm1(hs + s_out + 0.5 * g_out)
        hs = self.s_norm2(hs + self.s_ffn(hs))
        return hs.reshape(B, T, N, D)


class ASTGFormer(nn.Module):
    def __init__(self, num_nodes=170, steps_in=12, steps_out=12, in_channels=3, d_model=96, n_layers=3, n_heads=4):
        super().__init__()
        self.num_nodes = num_nodes
        self.steps_in = steps_in
        self.steps_out = steps_out
        self.in_channels = in_channels

        self.input_proj = nn.Linear(in_channels, 32)
        self.tod_emb = nn.Embedding(STEPS_PER_DAY, 16)
        self.dow_emb = nn.Embedding(7, 8)
        self.spatial_emb = nn.Parameter(torch.randn(num_nodes, 20) * 0.05)
        self.st_adapt_emb = nn.Parameter(torch.randn(steps_in, num_nodes, 20) * 0.05)
        # Adaptive graph node factor embeddings
        self.node_vec1 = nn.Parameter(torch.randn(num_nodes, 16) * 0.1)
        self.node_vec2 = nn.Parameter(torch.randn(num_nodes, 16) * 0.1)

        total_in = 32 + 16 + 8 + 20 + 20
        assert total_in == d_model
        self.blocks = nn.ModuleList([SpatioTemporalBlock(d_model, n_heads=n_heads, dropout=0.1) for _ in range(n_layers)])
        self.out_proj = nn.Sequential(
            nn.Linear(steps_in * d_model, d_model * 2),
            nn.GELU(),
            nn.Linear(d_model * 2, steps_out * in_channels),
        )

    def get_adaptive_adj(self):
        return torch.softmax(torch.relu(self.node_vec1 @ self.node_vec2.T), dim=-1)

    def forward(self, x, tod, dow):
        B, T, N, C = x.shape
        xf = self.input_proj(x)
        te = self.tod_emb(tod).unsqueeze(2).expand(B, T, N, -1)
        de = self.dow_emb(dow).unsqueeze(2).expand(B, T, N, -1)
        se = self.spatial_emb.unsqueeze(0).unsqueeze(0).expand(B, T, N, -1)
        ste = self.st_adapt_emb.unsqueeze(0).expand(B, T, N, -1)
        h = torch.cat([xf, te, de, se, ste], dim=-1)  # (B, T, N, 96)

        adp_adj = self.get_adaptive_adj()
        for blk in self.blocks:
            h = blk(h, adp_adj)

        h_flat = h.permute(0, 2, 1, 3).reshape(B, N, T * h.shape[-1])
        out = self.out_proj(h_flat).reshape(B, N, self.steps_out, self.in_channels).permute(0, 2, 1, 3)
        return out
