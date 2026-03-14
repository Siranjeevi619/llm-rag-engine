const Question = require('../models/Question');
const StudentPerformance = require('../models/StudentPerformance');

module.exports = async (req, res) => {
    try {
        const { studentId, questionId, selectedAnswer } = req.body;

        if (!studentId || !questionId || !selectedAnswer) {
            return res.status(400).json({ error: 'studentId, questionId, and selectedAnswer are required.' });
        }

        // 1. Validate against DB Question
        const question = await Question.findById(questionId).populate('sourceChunkId');

        if (!question) {
            return res.status(404).json({ error: 'Question not found.' });
        }

        const isCorrect = question.correctAnswer.toLowerCase().trim() === selectedAnswer.toLowerCase().trim();
        const topic = question.sourceChunkId.topic || 'General';

        // 2. Adjust Student Performance logic
        const update = {
            $inc: { performanceScore: isCorrect ? 1 : -1 },
            $push: { history: { questionId, isCorrect, submittedAt: new Date() } }
        };

        const result = await StudentPerformance.findOneAndUpdate(
            { studentId, topic },
            update,
            { new: true, upsert: true }
        );

        let newDifficultyState = 'medium';
        if (result.performanceScore > 2) newDifficultyState = 'hard';
        else if (result.performanceScore < -2) newDifficultyState = 'easy';

        res.status(200).json({
            correct: isCorrect,
            actualCorrectAnswer: question.correctAnswer,
            topic: topic,
            newPerformanceScore: result.performanceScore,
            newDifficultyState: newDifficultyState
        });

    } catch (error) {
        console.error('submitAnswer Error:', error);
        res.status(500).json({ error: 'Internal server error during answer submission.' });
    }
};
