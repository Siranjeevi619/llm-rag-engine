const mongoose = require('mongoose');

const studentPerformanceSchema = new mongoose.Schema({
    studentId: { type: String, required: true },
    topic: { type: String, required: true },
    performanceScore: { type: Number, default: 0 },
    history: [
        {
            questionId: { type: mongoose.Schema.Types.ObjectId, ref: 'Question' },
            isCorrect: { type: Boolean },
            submittedAt: { type: Date, default: Date.now }
        }
    ]
});

// Unique constraint to ensure one record per student per topic
studentPerformanceSchema.index({ studentId: 1, topic: 1 }, { unique: true });

module.exports = mongoose.model('StudentPerformance', studentPerformanceSchema);
