const ContentChunk = require('../models/ContentChunk');
const Question = require('../models/Question');
const StudentPerformance = require('../models/StudentPerformance');

module.exports = async (req, res) => {
    try {
        const { topic, studentId, limit = 5 } = req.query;

        if (!topic || !studentId) {
            return res.status(400).json({ error: 'topic and studentId are required.' });
        }

        // 1. Determine difficulty based on past performance
        let requestedDifficulty = 'medium';
        const performanceRecord = await StudentPerformance.findOne({ studentId, topic });

        if (performanceRecord) {
            const score = performanceRecord.performanceScore;
            if (score > 2) {
                requestedDifficulty = 'hard';
            } else if (score < -2) {
                requestedDifficulty = 'easy';
            }
        }

        // 2. Find relevant content chunks for this topic
        const chunks = await ContentChunk.find({ topic: { $regex: new RegExp(topic, "i") } }, '_id');
        const chunkIds = chunks.map(c => c._id);

        if (chunkIds.length === 0) {
            return res.status(404).json({ error: 'No content found for the given topic.' });
        }

        // 3. Fetch questions matching chunk sources and the requested difficulty
        const questions = await Question.aggregate([
            {
                $match: {
                    sourceChunkId: { $in: chunkIds },
                    difficulty: requestedDifficulty
                }
            },
            { $sample: { size: parseInt(limit) } },
            { $project: { correctAnswer: 0 } }
        ]);

        // Fallback logic
        if (questions.length === 0) {
            const fallbackQuestions = await Question.aggregate([
                { $match: { sourceChunkId: { $in: chunkIds } } },
                { $sample: { size: parseInt(limit) } },
                { $project: { correctAnswer: 0 } }
            ]);
            
            return res.status(200).json({
                message: `Could not find questions for adaptive difficulty '${requestedDifficulty}'. Falling back to random pool.`,
                questions: fallbackQuestions
            });
        }

        res.status(200).json({
            difficulty: requestedDifficulty,
            questions
        });
        
    } catch (error) {
        console.error('getQuiz Error:', error);
        res.status(500).json({ error: 'Internal server error while fetching quiz.' });
    }
};
