const mongoose = require('mongoose');

const contentChunkSchema = new mongoose.Schema({
    documentId: { type: mongoose.Schema.Types.ObjectId, ref: 'Document', required: true },
    topic: { type: String, default: 'General' },
    textContent: { type: String, required: true },
    chunkIndex: { type: Number, required: true }
});

module.exports = mongoose.model('ContentChunk', contentChunkSchema);
