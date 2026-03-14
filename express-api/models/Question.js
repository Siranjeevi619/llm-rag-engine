const mongoose = require('mongoose');

const questionSchema = new mongoose.Schema({
    sourceChunkId: { type: mongoose.Schema.Types.ObjectId, ref: 'ContentChunk', required: true },
    type: { type: String, enum: ['MCQ', 'TRUE_FALSE', 'FILL_IN_BLANK'], required: true },
    difficulty: { type: String, enum: ['easy', 'medium', 'hard'], default: 'medium' },
    questionText: { type: String, required: true },
    options: [String], // Only for MCQ
    correctAnswer: { type: String, required: true },
    generatedAt: { type: Date, default: Date.now }
});

module.exports = mongoose.model('Question', questionSchema);
