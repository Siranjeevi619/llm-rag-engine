const axios = require('axios');
const ContentChunk = require('../models/ContentChunk');
const Question = require('../models/Question');

const PYTHON_SERVICE_URL = process.env.PYTHON_SERVICE_URL || 'http://localhost:8000';

module.exports = async (req, res) => {
    try {
        const { documentId } = req.body;

        if (!documentId) {
            return res.status(400).json({ error: 'documentId is required.' });
        }

        // 1. Fetch chunks for the document ordered by index
        const chunks = await ContentChunk.find({ documentId }).sort({ chunkIndex: 1 });

        if (chunks.length === 0) {
            return res.status(404).json({ error: 'No chunks found for the specified document.' });
        }

        const text_chunks = chunks.map(chunk => chunk.textContent);

        // 2. Call python AI service
        const pythonResponse = await axios.post(`${PYTHON_SERVICE_URL}/generate`, {
            text_chunks
        });

        const generatedQuestions = pythonResponse.data.questions;

        if (!generatedQuestions || generatedQuestions.length === 0) {
            return res.status(500).json({ error: 'Failed to generate questions. Model may have refused or errored.' });
        }

        // 3. Cleanup: Delete existing questions for this document's chunks
        const chunkIds = chunks.map(c => c._id);
        await Question.deleteMany({ sourceChunkId: { $in: chunkIds } });

        // 4. Map to Question Mongoose model
        const questionDocs = generatedQuestions.map(q => {
            // Re-associate with the source chunk ID using chunkIndex from python response
            const sourceChunk = chunks[q.chunkIndex];

            return {
                sourceChunkId: sourceChunk._id,
                type: q.type,
                difficulty: q.difficulty || 'medium',
                questionText: q.questionText,
                options: q.options || [],
                correctAnswer: q.correctAnswer
            };
        });

        // 5. Save to MongoDB
        const savedQuestions = await Question.insertMany(questionDocs);

        res.status(200).json({
            message: 'Quiz generation successful',
            questionsGenerated: savedQuestions.length
        });
        
    } catch (error) {
        const errorData = error.response?.data || error.message;
        console.error('Generation Error:', errorData);
        
        const statusCode = error.response?.status || 500;
        const errorMessage = typeof errorData === 'object' ? (errorData.detail || errorData.error || 'Internal server error during quiz generation.') : errorData;
        
        res.status(statusCode).json({ error: errorMessage });
    }
};
