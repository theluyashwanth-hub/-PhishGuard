# Model provenance

PhishGuard uses the page classifier and tokenizer from S. S. Roy and S. Nilizadeh's [PhishLang research](https://arxiv.org/abs/2408.05667). The demo URL training script also initializes its weights from this checkpoint.

The installer checks out only the model directory from [the pinned repository revision](https://github.com/theluyashwanth-hub/phishlang/tree/6b7283854ef8a6edc73f945c1ce7e51b2e1dc4fd/src/model). The original weights and training archives are excluded from the PhishGuard Git repository. Check the applicable permissions before redistributing weights or derivatives.
